import { Filter, GlProgram, GpuProgram, UniformGroup } from 'pixi.js';

const VERT = `in vec2 aPosition;
out vec2 vTextureCoord;
uniform vec4 uInputSize;
uniform vec4 uOutputFrame;
uniform vec4 uOutputTexture;
vec4 filterVertexPosition(void) {
  vec2 position = aPosition * uOutputFrame.zw + uOutputFrame.xy;
  position.x = position.x * (2.0 / uOutputTexture.x) - 1.0;
  position.y = position.y * (2.0 * uOutputTexture.z / uOutputTexture.y) - uOutputTexture.z;
  return vec4(position, 0.0, 1.0);
}
vec2 filterTextureCoord(void) {
  return aPosition * (uOutputFrame.zw * uInputSize.zw);
}
void main(void) {
  gl_Position = filterVertexPosition();
  vTextureCoord = filterTextureCoord();
}`;

const WGSL_HEAD = `
struct GlobalFilterUniforms {
  uInputSize: vec4<f32>,
  uInputPixel: vec4<f32>,
  uInputClamp: vec4<f32>,
  uOutputFrame: vec4<f32>,
  uGlobalFrame: vec4<f32>,
  uOutputTexture: vec4<f32>,
};
@group(0) @binding(0) var<uniform> gfu: GlobalFilterUniforms;
@group(0) @binding(1) var uTexture: texture_2d<f32>;
@group(0) @binding(2) var uSampler: sampler;
struct VSOutput {
  @builtin(position) position: vec4<f32>,
  @location(0) uv: vec2<f32>,
};
fn filterVertexPosition(aPosition: vec2<f32>) -> vec4<f32> {
  var position = aPosition * gfu.uOutputFrame.zw + gfu.uOutputFrame.xy;
  position.x = position.x * (2.0 / gfu.uOutputTexture.x) - 1.0;
  position.y = position.y * (2.0 * gfu.uOutputTexture.z / gfu.uOutputTexture.y) - gfu.uOutputTexture.z;
  return vec4(position, 0.0, 1.0);
}
fn filterTextureCoord(aPosition: vec2<f32>) -> vec2<f32> {
  return aPosition * (gfu.uOutputFrame.zw * gfu.uInputSize.zw);
}
@vertex
fn mainVertex(@location(0) aPosition: vec2<f32>) -> VSOutput {
  return VSOutput(filterVertexPosition(aPosition), filterTextureCoord(aPosition));
}
`;

const CAST_FRAG = `in vec2 vTextureCoord;
out vec4 finalColor;
uniform sampler2D uTexture;
uniform highp vec4 uInputSize;
uniform highp vec4 uInputClamp;
uniform float uThick;
uniform float uRimW;
uniform float uRimA;
uniform float uContourA;
uniform vec3 uColor;
uniform vec3 uRimColor;

float tap(vec2 o) {
  return texture(uTexture, clamp(vTextureCoord + o, uInputClamp.xy, uInputClamp.zw)).a;
}

void main(void) {
  vec4 c = texture(uTexture, vTextureCoord);
  vec2 p = uInputSize.zw * uThick;
  vec2 d = p * 0.7071;
  float a1 = max(max(max(tap(vec2(p.x, 0.0)), tap(vec2(-p.x, 0.0))), max(tap(vec2(0.0, p.y)), tap(vec2(0.0, -p.y)))),
                 max(max(tap(d), tap(-d)), max(tap(vec2(d.x, -d.y)), tap(vec2(-d.x, d.y)))));
  vec2 q = uInputSize.zw * (uThick + uRimW);
  float r = max(max(tap(vec2(q.x, 0.0)), tap(vec2(-q.x, 0.0))), max(tap(vec2(0.0, q.y)), tap(vec2(0.0, -q.y))));
  float a2 = max(a1, r * 0.85);
  // the ink line at its own opacity over the scene; the rim only outside it
  vec4 under = vec4(uColor, 1.0) * (a1 * uContourA) + vec4(uRimColor, 1.0) * (a2 * (1.0 - a1) * uRimA);
  finalColor = c + under * (1.0 - c.a);
}`;

const CAST_WGSL =
  WGSL_HEAD +
  `
struct CastUniforms {
  uThick: f32,
  uRimW: f32,
  uRimA: f32,
  uContourA: f32,
  uColor: vec3<f32>,
  uRimColor: vec3<f32>,
};
@group(1) @binding(0) var<uniform> cu: CastUniforms;
fn ctap(uv: vec2<f32>, o: vec2<f32>) -> f32 {
  return textureSample(uTexture, uSampler, clamp(uv + o, gfu.uInputClamp.xy, gfu.uInputClamp.zw)).a;
}
@fragment
fn mainFragment(@location(0) uv: vec2<f32>, @builtin(position) position: vec4<f32>) -> @location(0) vec4<f32> {
  let c = textureSample(uTexture, uSampler, uv);
  let p = gfu.uInputSize.zw * cu.uThick;
  let d = p * 0.7071;
  let a1 = max(max(max(ctap(uv, vec2(p.x, 0.0)), ctap(uv, vec2(-p.x, 0.0))), max(ctap(uv, vec2(0.0, p.y)), ctap(uv, vec2(0.0, -p.y)))),
               max(max(ctap(uv, d), ctap(uv, -d)), max(ctap(uv, vec2(d.x, -d.y)), ctap(uv, vec2(-d.x, d.y)))));
  let q = gfu.uInputSize.zw * (cu.uThick + cu.uRimW);
  let r = max(max(ctap(uv, vec2(q.x, 0.0)), ctap(uv, vec2(-q.x, 0.0))), max(ctap(uv, vec2(0.0, q.y)), ctap(uv, vec2(0.0, -q.y))));
  let a2 = max(a1, r * 0.85);
  let under = vec4(cu.uColor, 1.0) * (a1 * cu.uContourA) + vec4(cu.uRimColor, 1.0) * (a2 * (1.0 - a1) * cu.uRimA);
  return c + under * (1.0 - c.a);
}
`;

export class CastFilter extends Filter {
  constructor(color: number) {
    const rgb = (c: number): Float32Array => new Float32Array([((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255]);
    super({
      glProgram: GlProgram.from({ vertex: VERT, fragment: CAST_FRAG, name: 'rw-cast' }),
      gpuProgram: GpuProgram.from({ vertex: { source: CAST_WGSL, entryPoint: 'mainVertex' }, fragment: { source: CAST_WGSL, entryPoint: 'mainFragment' } }),
      resources: {
        castUniforms: new UniformGroup({
          uThick: { value: 3, type: 'f32' },
          uRimW: { value: 1.5, type: 'f32' },
          uRimA: { value: 0.5, type: 'f32' },
          uContourA: { value: 0.8, type: 'f32' },
          uColor: { value: rgb(color), type: 'vec3<f32>' },
          uRimColor: { value: new Float32Array([1, 0.945, 0.84]), type: 'vec3<f32>' },
        }),
      },
      padding: 6,
      resolution: 'inherit',
    });
  }

  setThickness(contourPx: number, rimPx: number, contourA: number): void {
    const u = this.resources.castUniforms.uniforms;
    const line = contourA > 0 ? contourPx : 0;
    u.uThick = line;
    u.uRimW = rimPx;
    u.uContourA = Math.max(0, Math.min(1, contourA));
    this.padding = Math.ceil(line + rimPx) + 2;
  }

  setRim(rgb: ArrayLike<number>, alpha: number): void {
    const u = this.resources.castUniforms.uniforms;
    const c = u.uRimColor as Float32Array;
    c[0] = rgb[0];
    c[1] = rgb[1];
    c[2] = rgb[2];
    u.uRimA = Math.max(0, Math.min(1, alpha));
  }
}

const GRADE_FRAG = `in vec2 vTextureCoord;
out vec4 finalColor;
uniform sampler2D uTexture;
uniform highp vec4 uInputSize;
uniform highp vec4 uOutputFrame;
uniform float uTime;
uniform float uVig;
uniform float uGrain;
uniform float uSat;
uniform vec2 uLane;
uniform vec3 uLift;
uniform vec3 uGamma;
uniform vec3 uGain;

float hash(vec2 p) {
  return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void main(void) {
  vec4 c = texture(uTexture, vTextureCoord);
  vec3 col = c.a > 0.0 ? c.rgb / c.a : vec3(0.0);
  // lift, gamma, gain and saturation from the zone's look (near neutral); no white-balance shift of its own:
  // the art carries the colour (V2.9)
  col = col * uGain + uLift * (1.0 - col);
  col = pow(max(col, vec3(0.0)), 1.0 / max(uGamma, vec3(0.05)));
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(l), col, uSat);
  // a vignette, kept off the lane
  vec2 uv = vTextureCoord * uInputSize.xy / uOutputFrame.zw;
  vec2 d = uv - 0.5;
  d.x *= 1.2;
  float v = smoothstep(0.42, 0.9, length(d));
  float lane = smoothstep(uLane.x - 0.08, uLane.x, uv.y) * (1.0 - smoothstep(uLane.y, uLane.y + 0.05, uv.y));
  v *= 1.0 - lane;
  col *= 1.0 - v * uVig;
  // a triangular dither of one 8-bit step (no banding in skies or the vignette) and a whisper of grain
  vec2 fc = floor(gl_FragCoord.xy);
  float n1 = hash(fc + vec2(uTime * 37.0, uTime * 91.0));
  float n2 = hash(fc.yx + vec2(uTime * 13.0, uTime * 57.0));
  col += (n1 + n2 - 1.0) / 255.0 + (n1 - 0.5) * uGrain;
  finalColor = vec4(col * c.a, c.a);
}`;

const GRADE_WGSL =
  WGSL_HEAD +
  `
struct GradeUniforms {
  uTime: f32,
  uVig: f32,
  uGrain: f32,
  uSat: f32,
  uLane: vec2<f32>,
  uLift: vec3<f32>,
  uGamma: vec3<f32>,
  uGain: vec3<f32>,
};
@group(1) @binding(0) var<uniform> gu: GradeUniforms;
fn hash(p: vec2<f32>) -> f32 {
  return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}
@fragment
fn mainFragment(@location(0) uv: vec2<f32>, @builtin(position) position: vec4<f32>) -> @location(0) vec4<f32> {
  let c = textureSample(uTexture, uSampler, uv);
  var col = select(vec3(0.0), c.rgb / max(c.a, 0.0001), c.a > 0.0);
  col = col * gu.uGain + gu.uLift * (vec3(1.0) - col);
  col = pow(max(col, vec3(0.0)), vec3(1.0) / max(gu.uGamma, vec3(0.05)));
  let l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(l), col, gu.uSat);
  let suv = uv * gfu.uInputSize.xy / gfu.uOutputFrame.zw;
  var d = suv - vec2(0.5);
  d.x = d.x * 1.2;
  var v = smoothstep(0.42, 0.9, length(d));
  let lane = smoothstep(gu.uLane.x - 0.08, gu.uLane.x, suv.y) * (1.0 - smoothstep(gu.uLane.y, gu.uLane.y + 0.05, suv.y));
  v = v * (1.0 - lane);
  col = col * (1.0 - v * gu.uVig);
  let fc = floor(position.xy);
  let n1 = hash(fc + vec2(gu.uTime * 37.0, gu.uTime * 91.0));
  let n2 = hash(fc.yx + vec2(gu.uTime * 13.0, gu.uTime * 57.0));
  col = col + vec3((n1 + n2 - 1.0) / 255.0 + (n1 - 0.5) * gu.uGrain);
  return vec4(col * c.a, c.a);
}
`;

export class GradeFilter extends Filter {
  constructor() {
    super({
      glProgram: GlProgram.from({ vertex: VERT, fragment: GRADE_FRAG, name: 'rw-grade' }),
      gpuProgram: GpuProgram.from({ vertex: { source: GRADE_WGSL, entryPoint: 'mainVertex' }, fragment: { source: GRADE_WGSL, entryPoint: 'mainFragment' } }),
      resources: {
        gradeUniforms: new UniformGroup({
          uTime: { value: 0, type: 'f32' },
          uVig: { value: 0.28, type: 'f32' },
          uGrain: { value: 0.006, type: 'f32' },
          uSat: { value: 1, type: 'f32' },
          uLane: { value: new Float32Array([0.5, 0.8]), type: 'vec2<f32>' },
          uLift: { value: new Float32Array([0, 0, 0]), type: 'vec3<f32>' },
          uGamma: { value: new Float32Array([1, 1, 1]), type: 'vec3<f32>' },
          uGain: { value: new Float32Array([1, 1, 1]), type: 'vec3<f32>' },
        }),
      },
      resolution: 'inherit',
    });
  }

  set(time: number, laneTop: number, laneBottom: number, grain: number): void {
    const u = this.resources.gradeUniforms.uniforms;
    u.uTime = time % 100;
    u.uGrain = grain;
    const lane = u.uLane as Float32Array;
    lane[0] = laneTop;
    lane[1] = laneBottom;
  }

  setLook(lift: ArrayLike<number>, gamma: ArrayLike<number>, gain: ArrayLike<number>, sat: number, vignette: number): void {
    const u = this.resources.gradeUniforms.uniforms;
    const L = u.uLift as Float32Array;
    const G = u.uGamma as Float32Array;
    const N = u.uGain as Float32Array;
    for (let i = 0; i < 3; i++) {
      L[i] = lift[i];
      G[i] = gamma[i];
      N[i] = gain[i];
    }
    u.uSat = sat;
    u.uVig = vignette;
  }
}

const REFLECT_FRAG = `in vec2 vTextureCoord;
out vec4 finalColor;
uniform sampler2D uTexture;
uniform highp vec4 uInputSize;
uniform highp vec4 uOutputFrame;
uniform highp vec4 uInputClamp;
uniform float uTime;
uniform float uAmp;
uniform float uFreq;
uniform float uAlpha;
uniform vec3 uTint;

void main(void) {
  vec2 f = vTextureCoord * uInputSize.xy / uOutputFrame.zw;
  float w = sin(f.y * uFreq + uTime * 2.2) * 0.65 + sin(f.y * uFreq * 2.3 - uTime * 3.4 + f.x * 37.0) * 0.35;
  vec2 uv = vTextureCoord + vec2(w * uAmp * (0.35 + f.y) * uOutputFrame.z / uInputSize.x, 0.0);
  vec4 c = texture(uTexture, clamp(uv, uInputClamp.xy, uInputClamp.zw));
  float fade = 1.0 - smoothstep(0.0, 1.0, f.y);
  finalColor = vec4(c.rgb * uTint, c.a) * (uAlpha * fade);
}`;

const REFLECT_WGSL =
  WGSL_HEAD +
  `
struct ReflectUniforms {
  uTime: f32,
  uAmp: f32,
  uFreq: f32,
  uAlpha: f32,
  uTint: vec3<f32>,
};
@group(1) @binding(0) var<uniform> ru: ReflectUniforms;
@fragment
fn mainFragment(@location(0) uv: vec2<f32>, @builtin(position) position: vec4<f32>) -> @location(0) vec4<f32> {
  let f = uv * gfu.uInputSize.xy / gfu.uOutputFrame.zw;
  let w = sin(f.y * ru.uFreq + ru.uTime * 2.2) * 0.65 + sin(f.y * ru.uFreq * 2.3 - ru.uTime * 3.4 + f.x * 37.0) * 0.35;
  let suv = uv + vec2(w * ru.uAmp * (0.35 + f.y) * gfu.uOutputFrame.z / gfu.uInputSize.x, 0.0);
  let c = textureSample(uTexture, uSampler, clamp(suv, gfu.uInputClamp.xy, gfu.uInputClamp.zw));
  let fade = 1.0 - smoothstep(0.0, 1.0, f.y);
  return vec4(c.rgb * ru.uTint, c.a) * (ru.uAlpha * fade);
}
`;

export class ReflectFilter extends Filter {
  constructor() {
    super({
      glProgram: GlProgram.from({ vertex: VERT, fragment: REFLECT_FRAG, name: 'rw-reflect' }),
      gpuProgram: GpuProgram.from({ vertex: { source: REFLECT_WGSL, entryPoint: 'mainVertex' }, fragment: { source: REFLECT_WGSL, entryPoint: 'mainFragment' } }),
      resources: {
        reflectUniforms: new UniformGroup({
          uTime: { value: 0, type: 'f32' },
          uAmp: { value: 0.002, type: 'f32' },
          uFreq: { value: 40, type: 'f32' },
          uAlpha: { value: 0.28, type: 'f32' },
          uTint: { value: new Float32Array([0.52, 0.7, 0.76]), type: 'vec3<f32>' },
        }),
      },
      padding: 0,
      resolution: 'inherit',
    });
  }

  set(time: number, amp: number, freq: number, alpha: number): void {
    const u = this.resources.reflectUniforms.uniforms;
    u.uTime = time % 1000;
    u.uAmp = amp;
    u.uFreq = freq;
    u.uAlpha = alpha;
  }
}
