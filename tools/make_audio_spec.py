#!/usr/bin/env python3
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SFX_EP = "elevenlabs/sound-effects/v3"
TTS_EP = "elevenlabs/tts/eleven-v4"
MUSIC_EP = "elevenlabs/music/v2.5"

ANNOUNCER = "2EiwWnXFnvU5JabPnv8n"
RANGER = "TX3LPaxmHKxFdv7VOQHJ"

ARCADE = "cartoon arcade action game sound effect"

SFX = {
    "shot_carbine": dict(snap=True, n=3, dur=0.5, cut=0.32, lufs=-29, text=f"a single crisp carbine rifle shot, a sharp bright snappy crack with a tight dry tail, {ARCADE}, very short"),
    "shot_mg": dict(snap=True, n=3, dur=0.5, cut=0.2, lufs=-30, treat="tight", text=f"one single round from a heavy machine gun, a deep chunky thudding bang with low punch, dry, {ARCADE}, extremely short"),
    "shot_shotgun": dict(snap=True, n=2, dur=1.0, cut=0.95, lufs=-23, text=f"a fat booming pump-action shotgun blast immediately followed by a quick chunky pump rack, ka-chunk, {ARCADE}, punchy"),
    "shot_launcher": dict(snap=True, n=2, dur=0.7, cut=0.6, lufs=-25, text=f"a grenade launcher tube firing, a hollow deep thoomp like a big cork popping out of a steel pipe, {ARCADE}, short"),
    "enemy_shot": dict(snap=True, n=3, dur=0.5, cut=0.4, lufs=-29, text=f"a slow enemy rifle shot from a few metres away, a round mid-pitched pop-bang with a soft whoosh, {ARCADE}, short"),
    "enemy_pistol": dict(snap=True, n=2, dur=0.5, cut=0.35, lufs=-30, text=f"a small pistol shot from a few metres away, a light snappy pop, {ARCADE}, short"),
    "nest_burst": dict(snap=True, n=2, dur=1.0, cut=1.0, lufs=-25, text=f"a heavy tripod machine gun firing one rapid burst of exactly five rounds, rat-tat-tat-tat-tat, chunky, slightly distant, {ARCADE}"),
    "hit_body": dict(snap=True, n=3, dur=0.5, cut=0.3, lufs=-30, text=f"a slapstick hit on a padded soldier's jacket, a soft punchy whack and thump with a little cloth rustle, comic, no voice, {ARCADE}, short"),
    "hit_steel": dict(snap=True, n=3, dur=0.5, cut=0.35, lufs=-31, text=f"a bullet striking a thick steel plate, a bright metallic ping-clank, {ARCADE}, short"),
    "ricochet": dict(snap=True, n=3, dur=0.7, cut=0.6, lufs=-30, text=f"a bullet ricocheting off a steel shield, a quick metallic ping then a short zinging whine as it glances away, classic cartoon ricochet, {ARCADE}"),
    "explosion": dict(snap=True, n=3, dur=1.5, cut=1.4, lufs=-21, text="a punchy arcade action game explosion, a deep boom with a crunchy blast of sand and scrap debris scattering, short tail, dry studio recording"),
    "explosion_big": dict(snap=True, n=2, dur=2.6, cut=3.2, lufs=-18, treat="deep", text="a huge powerful explosion, a massive deep booming blast with a long rumbling roar, then heavy scrap metal debris crashing and clattering down, arcade action game, dry studio recording"),
    "grenade_throw": dict(n=2, dur=0.5, cut=0.35, lufs=-33, text="a quick swish of an arm throwing a hand grenade, a short airy whoosh with a cloth flutter, no impact, short"),
    "grenade_bounce": dict(snap=True, n=2, dur=0.5, cut=0.35, lufs=-31, text="a small metal hand grenade landing and bouncing once on hard ground, a dull metallic clunk with a little tink, short"),
    "drum_hit": dict(snap=True, n=2, dur=0.6, cut=0.45, lufs=-30, text=f"a bullet hitting an empty steel oil drum, a dull hollow metallic bonk, {ARCADE}, short"),
    "crate_break": dict(snap=True, n=2, dur=0.8, cut=0.75, lufs=-26, text=f"a wooden supply crate smashed apart, a cartoon splintering crunch with planks clattering down, {ARCADE}, short"),
    "jump": dict(n=2, dur=0.5, cut=0.3, lufs=-34, text="a quick airy whoosh of a soldier leaping up, a cloth flap and a light jingle of webbing gear, short, no footstep, no voice, dry studio recording"),
    "land": dict(snap=True, n=2, dur=0.5, cut=0.3, lufs=-32, text="a soldier's boots landing on the ground after a jump, a solid thump with a little rattle of gear, short, no voice"),
    "roll": dict(n=2, dur=0.6, cut=0.5, lufs=-32, text="a fast cloth whoosh and a soft body thud on sand as a soldier tumbles, a rattle of webbing gear, short, no voice, dry studio recording"),
    "hurt": dict(n=2, dur=0.6, cut=0.5, lufs=-25, text="a cartoon hit sting, a hollow comic bonk with a quick short grunt from a young woman, 'oof!', slapstick, not painful"),
    "hero_down": dict(n=1, dur=1.8, cut=1.8, lufs=-24, text="a heavy comic thud as a soldier is knocked flat, a body flopping down onto sand with a soft clatter of webbing gear and a canteen, no voice, dry studio recording"),
    "step_sand": dict(snap=True, n=3, dur=0.5, cut=0.22, lufs=-38, text="a single soldier's boot footstep on wet sand, a soft squelchy thud, close, very short"),
    "step_steel": dict(snap=True, n=3, dur=0.5, cut=0.22, lufs=-38, text="a single soldier's boot footstep on a steel deck plate, a hard metallic clank-thud, close, very short"),
    "step_wood": dict(snap=True, n=3, dur=0.5, cut=0.22, lufs=-38, text="a single soldier's boot footstep on a thick timber dock plank, a hollow wooden knock, close, very short"),
    "pickup_weapon": dict(snap=True, n=1, dur=0.8, cut=0.7, lufs=-24, text="grabbing a heavy weapon ammunition crate, a chunky metal latch clack and a satisfying gun-cocking rack, ka-chak, short"),
    "pickup_item": dict(snap=True, n=1, dur=0.5, cut=0.45, lufs=-28, text="picking up a pouch of hand grenades, a quick metallic clink and clack, satisfying, short"),
    "heart": dict(n=1, dur=0.8, cut=0.8, lufs=-26, text="health pickup in an arcade game, a cheerful short rising jingle of three quick bright notes on xylophone and synth brass"),
    "captive_free": dict(n=1, dur=0.8, cut=0.7, lufs=-28, text="a knife slicing through a thick hemp rope, a quick fibrous snap and the loose rope dropping onto sand, short, dry studio recording"),
    "captive_thanks": dict(n=1, lufs=-22, tts=dict(voice=RANGER, text="[cheerful] Thanks, Sarge!", stability=0.4)),
    "enemy_yelp": dict(n=4, dur=0.7, cut=0.6, lufs=-27, text="a goofy cartoon henchman yelping in surprise as he gets knocked over, a short silly wordless 'whoa-ho!', comic, male, slapstick"),
    "rusher_yell": dict(n=3, dur=0.9, cut=0.85, lufs=-27, text="a goofy cartoon soldier charging in with a short silly wordless battle cry, 'yaaah!', comic, male, slapstick"),
    "canopy": dict(n=1, dur=0.9, cut=0.85, lufs=-30, text="a parachute canopy snapping open with a big cloth whump and a brief flutter, short"),
    "tank_engine": dict(n=1, dur=5.0, lufs=-27, loop=True, text="a huge diesel bulldozer tank rumbling at idle inside a steel hangar, a deep chugging engine with steady clanking steel tracks and a grinding chassis, continuous and steady, heavy machinery only, no ambience"),
    "tank_shove": dict(n=1, dur=2.2, cut=2.2, lufs=-21, text="a giant heavy bulldozer pushing a pile of scrap, a deep diesel engine roaring under load, a steel blade scraping and grinding along concrete, metal debris crunching and tumbling, heavy machinery, no ambience"),
    "tank_cannon": dict(snap=True, n=2, dur=1.3, cut=1.2, lufs=-21, text=f"a big tank cannon firing, a deep booming cannon blast with a metallic recoil clank, {ARCADE}, short tail"),
    "tank_hurt": dict(snap=True, n=3, dur=0.6, cut=0.5, lufs=-28, text=f"a heavy round striking a huge thick steel armour plate, a deep metallic clank-ping with a short rattle, {ARCADE}, short"),
    "tank_death": dict(n=1, dur=4.0, cut=4.0, lufs=-18, text="a huge armoured bulldozer breaking down, the engine sputters and coughs, metal panels clang and fall off, then a big rumbling cartoon explosion with scrap metal raining down"),
    "shell_whistle": dict(n=1, dur=1.5, cut=1.4, lufs=-28, text="cartoon falling bomb whistle, one long descending whistling tone from high to low as a shell drops out of the sky, no explosion"),
    "bonk": dict(snap=True, n=3, dur=0.5, cut=0.3, lufs=-30, pi=0.8, text="cartoon metal bonk: a boot stomping on an empty steel helmet, a hollow tinny metallic clonk like a mallet hitting an empty steel bucket, short metallic resonance, slapstick, short"),
    "boing": dict(snap=True, n=2, dur=0.5, cut=0.35, lufs=-35, pi=0.8, text="trampoline bounce: a body landing on a taut canvas trampoline bed, a deep stretchy fabric thwump as the canvas stretches and springs back up, springy, dry studio recording, short"),
    "kick": dict(n=3, dur=0.5, cut=0.3, lufs=-30, pi=0.8, text=f"a fast martial arts boot kick, a sharp loud swoosh of a leg cutting through the air instantly followed by a solid punchy thud of the boot connecting, {ARCADE}, very short"),
    "splash": dict(snap=True, n=2, dur=1.0, cut=0.75, lufs=-29, text="a soldier falling into a river, a big heavy water splash with a deep plunge and a short spray of water droplets, no voice, no ambience, dry studio recording, short"),
    "pop": dict(snap=True, n=2, dur=0.6, cut=0.45, lufs=-30, pi=0.8, text="a parachute canopy bursting: a sharp fast rip of tearing nylon fabric, then a quick flutter of loose cloth, dry studio recording, short"),
    "crumble": dict(snap=True, n=2, dur=1.0, cut=0.75, lufs=-28, pi=0.8, text=f"an old plank and stone ledge breaking under a soldier's weight, a sharp splintering crack of old timber, then broken planks and stone chunks collapsing and clattering down, {ARCADE}, short"),
    "dud_thunk": dict(snap=True, n=1, dur=0.8, cut=0.65, lufs=-27, pi=0.8, text="a heavy steel artillery shell slamming into soft sand without exploding, a deep heavy thud with a crunch of sand, followed by a soft steady hiss of smoke from the smouldering shell, dry studio recording, short"),
    "arc_zap": dict(snap=True, n=2, dur=0.5, cut=0.35, lufs=-30, treat="zap", text=f"a single electric spark discharge from a coil gun, one dry sharp snapping crack of high voltage with a very short crackling electrical tail, mid-high pitched, tight and clean, {ARCADE}, very short"),
    "rocket_fire": dict(snap=True, n=1, dur=0.7, cut=0.5, lufs=-27, text=f"a recoilless rifle firing: a loud hollow boom with a sharp burst of hissing gas blasting out of the back of the tube, a short whoosh of smoke, {ARCADE}, short"),
    "rocket_dud": dict(snap=True, n=1, dur=0.7, cut=0.5, lufs=-28, pi=0.7, text="a heavy iron artillery shell falling onto rocky ground: a loud dull heavy thud and a dead iron clunk, it rolls to a stop, then a short fizzling hiss of smoke, dry studio recording, short"),
    "sniper_lock": dict(snap=True, n=1, dur=0.5, cut=0.25, lufs=-30, pi=0.8, text="two quick dry mechanical clicks of a rifle scope turret being adjusted, tick-tick, tiny hard metal clicks close up, no tone, dry studio recording, extremely short"),
    "sniper_shot": dict(snap=True, n=1, dur=1.0, cut=0.8, lufs=-28, text=f"a single hard long-range sniper rifle shot, one loud sharp supersonic crack followed by a long thin fading tail, {ARCADE}"),
    "flame_loop": dict(n=1, dur=1.8, lufs=-31, loop=True, text="the steady roar of a flamethrower jet held wide open, an unbroken roaring rush of burning fuel under pressure, constant volume, no pauses, continuous"),
    "tank_burst": dict(snap=True, n=1, dur=1.1, cut=0.9, lufs=-21, text=f"a fuel tank exploding, a deep heavy WHOOMP of igniting gasoline with a big rushing roar of flame, short tail, {ARCADE}, dry studio recording"),
    "jet_loop": dict(n=1, dur=1.8, lufs=-34, loop=True, text="a small jet turbine engine running at a steady hover, a high whining turbine with a fast fluttering pulse of exhaust, constant pitch, continuous and steady, machine only, no ambience"),
    "jet_sputter": dict(n=1, dur=0.7, cut=0.7, lufs=-28, text="a small turbine engine cutting out: its whine coughs and sputters three times, then spins down in pitch and stops dead, machine only, short"),
    "heavy_spinup": dict(n=1, dur=1.0, cut=0.8, lufs=-28, treat="spinup", text=f"an electric motor spinning up the barrels of a rotary gatling gun, a whirring mechanical whine rising quickly in pitch, no shots fired, {ARCADE}, short"),
    "heavy_fire": dict(n=1, dur=1.3, lufs=-31, loop=True, text=f"a rotary gatling minigun firing continuously, a very fast burring rattle of shots, steady and constant, {ARCADE}"),
    "steam_vent": dict(n=1, dur=1.4, cut=1.2, lufs=-29, text="a burst of pressurized steam venting from a valve on a machine, a loud rushing hiss that quickly tails off to nothing, no whistle, dry studio recording"),
    "boat_engine": dict(n=1, dur=2.3, lufs=-30, loop=True, align=True, text="a small old diesel river launch motoring along, a steady put-put-put engine chug with water slapping against the wooden hull, continuous and steady, machine and water only"),
    "jeep_engine": dict(n=1, dur=2.3, lufs=-30, loop=True, align=True, text="a rough old four-cylinder military jeep engine idling, a steady lumpy rumbling idle with a slight rattle of loose metal, continuous and steady, machine only, no ambience"),
    "ram": dict(n=1, dur=0.9, cut=0.7, lufs=-24, text="a roaring motorboat engine surging to full throttle as the hull slams forward through the river, engine roar and a loud rushing spray of bow wave water together, short"),
    "ram_hit": dict(snap=True, n=1, dur=1.0, cut=0.8, lufs=-23, treat="deep", text=f"a boat ramming through a heavy timber log barrier, a huge wooden crash, thick logs smashing and splintering with a big splash of water, {ARCADE}, short"),
    "beach": dict(n=1, dur=1.4, cut=1.2, lufs=-24, text="a wooden boat hull running aground on a pebble beach, a heavy grinding scrape of the keel over shingle and gravel, slowing down and stopping with a final crunch, short"),
    "ride_on": dict(snap=True, n=1, dur=0.5, cut=0.4, lufs=-25, text="grabbing the handles of a heavy mounted machine gun, a solid metallic clunk then a quick bolt being racked, clack-chak, dry studio recording, short"),
    "veh_wreck": dict(snap=True, n=1, dur=1.4, cut=1.2, lufs=-21, text=f"a car exploding into pieces: one big boom, then pop, pop, pop of smaller blasts, and metal car parts and panels clanging and rattling as they land, {ARCADE}"),
    "log_creak": dict(n=1, dur=0.8, cut=0.6, lufs=-29, text="thick hemp ropes and a heavy timber log creaking and groaning under strain, a tense stretching wooden creak, then a sudden snap as it lets go, dry studio recording, short"),
    "log_whoosh": dict(n=1, dur=0.8, cut=0.6, lufs=-27, text="a huge heavy log swinging past fast, a deep low airy whoosh, no impact, short"),
    "spike_break": dict(snap=True, n=1, dur=0.8, cut=0.6, lufs=-26, text=f"a barricade of sharpened timber stakes smashed apart, a sharp splintering crack of thick wood and stakes clattering down, {ARCADE}, short"),
    "mine_click": dict(snap=True, n=1, dur=0.5, cut=0.2, lufs=-30, pi=0.8, text="a single ominous metal click of a landmine pressure plate being stepped on, one heavy dull mechanical click, close up, no tone, dry studio recording, extremely short"),
    "wire_snag": dict(n=1, dur=0.5, cut=0.4, lufs=-31, text="snagging on barbed wire, a taut steel wire twanging and sharp metal barbs scraping and rattling, dry studio recording, short"),
    "rock_crumble": dict(snap=True, n=1, dur=1.1, cut=0.9, lufs=-26, pi=0.6, text=f"a heavy stone wall collapsing: big rocks and stone blocks crashing down with deep heavy thuds, crunching rubble, then a trickle of gravel and dust, all stone, {ARCADE}, short"),
    "boulder_rumble": dict(n=1, dur=1.8, lufs=-32, loop=True, span=(0.10, 1.49), text="a heavy stone ball rolling steadily over stone flagstones, a continuous deep grinding rumble at constant volume, gravel crunching, no impacts"),
    "fire_crackle": dict(n=1, dur=2.3, lufs=-32, loop=True, text="a patch of spilled petrol burning on the ground, a soft steady roaring flutter of flames with light hissing and sizzling, continuous and steady"),
    "zap_water": dict(snap=True, n=1, dur=1.0, cut=0.8, lufs=-28, text="an electric arc striking a sheet of water, a sharp crackling electrical discharge spreading across the surface with a sizzling fizz, short"),
    "nitro": dict(n=1, dur=0.9, cut=0.9, lufs=-24, text="a rough old military jeep engine suddenly surging to full throttle, a snarling roar that kicks up hard with a rushing whoosh of air as it lunges forward, machine only, no ambience, short"),
    "jeep_hop": dict(snap=True, n=1, dur=0.5, cut=0.4, lufs=-31, text=f"a small jeep bouncing up off a bump, its steel leaf springs creaking up with a springy twang and the tyres leaving the ground with a quick scuff of dirt, no engine, {ARCADE}, very short"),
    "jeep_land": dict(snap=True, n=1, dur=0.6, cut=0.5, lufs=-27, text=f"a small jeep landing hard on a dirt road after a jump, a heavy rubbery thump of tyres with the suspension clunking and a spray of gravel, no engine, {ARCADE}, short"),
    "bike_engine": dict(n=1, dur=2.0, lufs=-32, loop=True, align=True, span=(0.55, 1.9), pi=0.6, text="a small fat-tyred three-wheeled motor buggy cruising at one constant speed, a buzzy single-cylinder motor held at a steady throttle with chunky tyres rolling on dirt, no revving, no gear changes, constant volume, continuous, machine only, no ambience"),
    "bike_crash": dict(snap=True, n=1, dur=1.2, cut=1.0, lufs=-24, text=f"a small three-wheeled motor buggy crashing on a dirt road, a hard crunch as it flips, then tumbling and clattering over and over, loose metal parts rattling, scraping to a stop, no explosion, {ARCADE}, short"),
    "mortar_fire": dict(snap=True, n=1, dur=0.6, cut=0.5, lufs=-26, text=f"a mortar firing, one hollow deep thump as a shell pops out of a short steel tube, a dull thoonk with a little puff of air, {ARCADE}, short"),
    "hatch_pop": dict(snap=True, n=1, dur=0.5, cut=0.45, lufs=-27, text=f"a heavy steel hatch lid flung open, a sharp metallic clang as it bangs back on its hinge with a short rattle, {ARCADE}, short"),
    "truck_rumble": dict(n=1, dur=3.0, lufs=-33, loop=True, align=True, text="a heavy old army truck driving steadily along a dirt road, a deep diesel engine drone with big tyres rumbling and crunching over gravel and a loose tailgate rattling, continuous and steady, machine only, no ambience"),
    "arch_whoosh": dict(n=1, dur=0.8, cut=0.8, lufs=-26, text="a huge low stone archway rushing past just overhead at speed, a deep heavy airy whoosh that swells and drops away, no impact, short"),
    "rotor_loop": dict(n=1, dur=2.0, lufs=-28, loop=True, align=True, text="a heavy twin-rotor helicopter hovering close overhead, a thick deep chopping wop-wop-wop of big rotor blades with a turbine whine under it, steady even beat, continuous, machine only, no ambience"),
    "vulture_rake": dict(snap=True, n=1, dur=1.2, cut=1.2, lufs=-25, text=f"a heavy machine gun firing down from above, one fast long burst of about ten rounds, a rapid deep chunky rat-tat-tat-tat-tat-tat, slightly distant, {ARCADE}"),
    "vbomb_drop": dict(snap=True, n=1, dur=1.0, cut=0.9, lufs=-29, pi=0.7, text="a cartoon falling bomb whistle: one loud clear whistling tone sliding down from high to low as a heavy bomb drops, starting with a single quick metal clack of a release latch, no explosion, short"),
    "vulture_hit": dict(snap=True, n=1, dur=0.6, cut=0.5, lufs=-28, text=f"a heavy round slamming into the armoured belly of a helicopter, a hard bright metallic clang with a short rattle of loose plates, {ARCADE}, short"),
    "vulture_death": dict(n=1, dur=4.0, cut=4.0, lufs=-18, text="a big helicopter's engine failing: the turbine coughs and the rotor whine spins downward in pitch as it spirals down, then a heavy crash into rock and scrap metal clattering and raining down, cartoon arcade action game, no voice"),
    "barricade_smash": dict(snap=True, n=1, dur=0.8, cut=0.7, lufs=-25, text=f"a jeep ramming through a timber barricade, a big splintering crash as thick planks and beams burst apart and clatter down, {ARCADE}, short"),
    "gate_open": dict(n=1, dur=2.5, cut=2.5, lufs=-24, text="a pair of huge heavy stone and timber gates grinding slowly open, a deep rumbling scrape of stone on stone, big wooden beams creaking and groaning, iron chains clanking, ending with a deep thud as they stop, no voice, no ambience"),
    "rain_loop": dict(n=1, dur=4.0, lufs=-35, loop=True, span=(0.0, 3.9), text="heavy rain pouring steadily onto steel ship decks and into the sea, a dense even hiss of rain with fine metallic pattering on steel plates, constant volume, continuous, no thunder, no wind, no voice"),
    "thunder": dict(n=2, dur=3.5, cut=3.5, lufs=-22, text="a close thunderclap: one sharp splitting crack of thunder right overhead, then a long deep rolling rumble that fades away, no rain, dry"),
    "bolt_strike": dict(snap=True, n=1, dur=1.2, cut=1.2, lufs=-21, text="a lightning bolt hitting a steel ship's deck right next to you, a blinding sharp explosive crack of high voltage, then a short sizzling electric crackle and buzz on the hot steel, no rain, short"),
    "plane_engine": dict(n=1, dur=2.0, lufs=-30, loop=True, align=True, text="a small old propeller float-plane flying steadily, a radial piston engine droning with a fast throbbing propeller buzz, constant pitch, continuous and steady, machine only, no wind, no ambience"),
    "plane_roll": dict(n=1, dur=0.7, cut=0.7, lufs=-28, text="a small propeller plane doing a fast barrel roll, a quick rising and falling whoosh of air with the engine note swooping up and down, no ambience, short"),
    "plane_guns": dict(snap=True, n=1, dur=0.5, cut=0.5, lufs=-29, text=f"twin light machine guns on a small plane firing one short tight burst of about six rounds, a fast crisp rattling brrrat, {ARCADE}, very short"),
    "bomb_drop": dict(snap=True, n=1, dur=0.8, cut=0.8, lufs=-30, pi=0.7, text="a short cartoon falling bomb whistle: one quick clear whistling tone sliding down from high to low as a small bomb drops away, no explosion, very short"),
    "flak_burst": dict(snap=True, n=1, dur=0.8, cut=0.7, lufs=-25, text=f"an anti-aircraft shell bursting in the air nearby, a sharp dry crump, one hard short bang with a puff of smoke, no debris, {ARCADE}, short"),
    "wave_warn": dict(n=1, dur=1.2, cut=1.2, lufs=-27, text="the sea heaving up against a steel ship's hull, a deep rising rush and swell of water building and gathering, no crash, no wind, short"),
    "wave_crash": dict(snap=True, n=1, dur=2.0, cut=2.0, lufs=-22, text="a big ocean wave breaking over a ship's steel deck, a heavy crashing slam of water, then a rushing wash of water pouring across the steel and draining away, no wind, no voice"),
    "harpoon_fire": dict(snap=True, n=1, dur=0.6, cut=0.5, lufs=-28, text=f"a spring-loaded harpoon gun firing, a sharp twanging thwang of a released spring and a short hiss of line whipping out, {ARCADE}, short"),
    "harpoon_stick": dict(snap=True, n=1, dur=0.6, cut=0.5, lufs=-29, text=f"a steel spear thudding deep into a thick wooden post, a solid thunk followed by a quick springy quivering vibration of the shaft, {ARCADE}, short"),
    "fuse_tick": dict(snap=True, n=1, dur=0.5, cut=0.12, lufs=-32, pi=0.8, text="one single short dry electrical tick of a timer relay, a tiny hard click, close up, no tone, no beep, dry studio recording, extremely short"),
    "torch_ground": dict(snap=True, n=1, dur=1.0, cut=1.0, lufs=-29, text="an arc welding torch striking a steel plate, a harsh loud buzzing electrical crackle and a sputtering spray of sparks, dry studio recording, short"),
    "turret_salvo": dict(snap=True, n=1, dur=2.0, cut=2.0, lufs=-21, treat="deep", text="two huge battleship guns firing almost together, a deep double BOOM-BOOM of heavy naval cannons, a huge concussive blast with a long rumbling tail, cartoon arcade action game, dry studio recording"),
    "turret_blast": dict(snap=True, n=1, dur=1.5, cut=1.1, lufs=-20, treat="deep", text="a huge naval gun fired right next to you, one single enormous concussive blast that punches the air with a deep shock, a short rumbling tail, cartoon arcade action game, dry studio recording"),
    "turret_death": dict(n=1, dur=4.0, cut=4.0, lufs=-18, text="a giant steel gun turret torn from its mounting: deep groaning and screeching of twisting metal, then a huge explosion, then the heavy turret falling into the sea with a long massive splash, cartoon arcade action game, no voice"),
    "sea_loop": dict(n=1, dur=4.0, lufs=-35, loop=True, text="a rough night sea against a stone quay, heavy waves sloshing and slapping against the wall with gusts of wind, constant and continuous, no rain, no thunder, no voice, no music"),
    "ui_tap": dict(snap=True, n=1, dur=0.5, cut=0.15, lufs=-30, text="a chunky steel push button being pressed, a short solid metallic click, tactile, dry"),
    "ui_start": dict(n=1, dur=1.0, cut=0.9, lufs=-22, text="a heavy rifle bolt racked with a chunky metal clack, followed by one big punchy drum hit, dry"),
    "go": dict(n=1, dur=0.8, cut=0.8, lufs=-23, text="a short punchy big band brass section stab, two quick bold notes, bah-BAH!, arcade game cue"),
    "combo": dict(n=1, dur=0.5, cut=0.4, lufs=-29, text="a quick bright arcade score blip, a short rising synth ding, cheerful, very short"),
    "checkpoint": dict(n=1, dur=1.3, cut=1.3, lufs=-24, text="a short triumphant big band jingle played by a trumpet section, three quick rising trumpet notes and a snare drum hit, checkpoint reached"),
    "mission_complete": dict(n=1, dur=4.5, cut=4.5, lufs=-19, text="a triumphant swaggering big band brass fanfare with a snare drum roll and a cymbal crash on the last chord, arcade victory jingle"),
    "vo_machine_gun": dict(n=1, lufs=-19, treat="voice", tts=dict(voice=ANNOUNCER, text="Machine gun!", stability=0.45)),
    "vo_shotgun": dict(n=1, lufs=-19, treat="voice", tts=dict(voice=ANNOUNCER, text="Shotgun!", stability=0.45)),
    "vo_launcher": dict(n=1, lufs=-19, treat="voice", tts=dict(voice=ANNOUNCER, text="Launcher!", stability=0.45)),
    "vo_mission_start": dict(n=1, lufs=-19, treat="voice", tts=dict(voice=ANNOUNCER, text="Mission start!", stability=0.45)),
    "vo_mission_complete": dict(n=1, lufs=-19, treat="voice", tts=dict(voice=ANNOUNCER, text="[excited] Mission complete!", stability=0.45)),
}

NO = ["piano", "cello", "vocals", "singing", "choir", "strings", "orchestral", "cinematic trailer", "synth pads",
      "bells", "whistling", "slow tempo", "ending", "fade out"]


def bars(n, bpm):
    return int(round(n * 4 * 60000 / bpm))


LEVEL_STYLE = ["instrumental", "big band brass section playing the lead melody: trumpets, trombones and saxophones",
               "brass-led swaggering surf rock big band", "punchy horn stabs and riffs", "twangy reverb electric guitar accents",
               "tight drum kit with snare fills", "walking electric bass", "clanking scrap metal percussion", "150 bpm",
               "cartoon action", "great production quality"]
NO_LEVEL = NO + ["heavy metal", "distorted guitar", "guitar solo"]
BOSS_STYLE = ["instrumental", "heavy swaggering big band surf rock showdown",
              "low brass and a twangy baritone guitar play the riff in unison", "trombones, tuba and baritone saxophones",
              "shrieking trumpet stabs", "pounding tom-toms and kick drum", "clanging anvil and scrap metal percussion",
              "170 bpm", "menacing but comic", "great production quality"]
NO_BOSS = NO + ["heavy metal", "distorted guitar", "synthesizer", "violin", "string section"]
TITLE_STYLE = ["instrumental", "big band brass fanfare: loud trumpets and trombones in unison", "snare drum roll",
               "cymbal crash", "surf rock band with twangy electric guitar and drum kit", "140 bpm",
               "confident heroic swagger", "great production quality"]
TITLE_GROOVE = ["swaggering surf rock big band groove", "twangy reverb electric guitar riff", "punchy trumpet and trombone stabs",
                "tight drum kit", "electric bass", "140 bpm", "keeps going, no ending"]
MUSIC = {
    "title": dict(lufs=-22, target=27.4, bpm=140, loop=True, plan=[
        ("[Fanfare]", bars(4, 140), TITLE_STYLE),
        ("[Groove]", bars(12, 140), TITLE_GROOVE),
        ("[Groove]", bars(4, 140), TITLE_GROOVE),
    ]),
    "level": dict(lufs=-25, target=89.6, bpm=150, loop=True, no=NO_LEVEL, plan=[
        ("[Main groove]", bars(8, 150), LEVEL_STYLE),
        ("[Horn theme]", bars(16, 150), ["the horn section plays the main melody", "twangy guitar answers", "driving drums"]),
        ("[Guitar and horns]", bars(16, 150), ["twangy surf guitar melody answered by punchy horn stabs", "driving drums",
                                               "clanking metal percussion"]),
        ("[Junkyard break]", bars(8, 150), ["drum and scrap metal percussion break", "walking bass", "short horn hits"]),
        ("[Horn theme]", bars(8, 150), ["the horn section plays the main melody", "full band", "builds back into the main groove"]),
        ("[Main groove]", bars(8, 150), LEVEL_STYLE, "high"),
        ("[Horn theme]", bars(6, 150), ["the horn section plays the main melody", "twangy guitar answers", "driving drums",
                                         "keeps driving, no ending"]),
    ]),
    "boss": dict(lufs=-24, target=56.5, bpm=170, loop=True, no=NO_BOSS, plan=[
        ("[Intro stomp]", bars(4, 170), BOSS_STYLE),
        ("[Boss riff]", bars(8, 170), ["low brass and baritone guitar riff in unison", "pounding drums", "anvil hits"]),
        ("[Attack]", bars(8, 170), ["shrieking trumpet stabs over the low brass riff", "driving drums"]),
        ("[Brass shout chorus]", bars(8, 170), ["full brass section shout chorus", "crashing cymbals", "pounding toms"]),
        ("[Junkyard break]", bars(8, 170), ["drums and clanging scrap metal percussion break", "tuba riff"]),
        ("[Attack]", bars(8, 170), ["shrieking trumpet stabs over the low brass riff", "driving drums"]),
        ("[Boss riff]", bars(8, 170), ["low brass and baritone guitar riff in unison", "pounding drums", "anvil hits"], "high"),
        ("[Attack]", bars(4, 170), ["shrieking trumpet stabs", "driving drums", "keeps driving, no ending"]),
    ]),
}


def jobs():
    out = []
    for name, d in SFX.items():
        for i in range(d["n"]):
            job = {"name": f"sfx_{name}_{i + 1}", "out": f"art-src/audio/sfx/{name}_{i + 1}.mp3"}
            if "tts" in d:
                t = d["tts"]
                job.update(endpoint=TTS_EP, input={"text": t["text"], "voice": t["voice"], "stability": t["stability"],
                                                   "output_format": "mp3_44100_128"})
            else:
                inp = {"text": d["text"], "duration_seconds": max(0.5, d["dur"]), "prompt_influence": d.get("pi", 0.5),
                       "output_format": "mp3_44100_128"}
                if d.get("loop"):
                    inp["loop"] = True
                job.update(endpoint=SFX_EP, input=inp)
            out.append(job)
    for name, d in MUSIC.items():
        chunks = []
        for t, ms, st, *adh in d["plan"]:
            c = {"text": t, "duration_ms": ms, "positive_styles": st, "negative_styles": d.get("no", NO)}
            if adh:
                c["context_adherence"] = adh[0]
            chunks.append(c)
        out.append({"name": f"music_{name}", "endpoint": MUSIC_EP, "out": f"art-src/audio/music/{name}.mp3",
                    "input": {"composition_plan": {"chunks": chunks}, "output_format": "mp3_44100_192"}})
    return out


def main():
    js = jobs()
    os.makedirs(os.path.join(ROOT, "tools/specs"), exist_ok=True)
    with open(os.path.join(ROOT, "tools/specs/audio.json"), "w") as f:
        json.dump(js, f, indent=1)
    print(len(js), "jobs ->", "tools/specs/audio.json")


if __name__ == "__main__":
    main()
