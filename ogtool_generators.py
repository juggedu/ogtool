"""Local, bounded username generation. No network activity here."""
import itertools
import random
import re
import string

LETTERS = string.ascii_lowercase
DIGITS = string.digits
ALNUM = LETTERS + DIGITS
VOWELS = "aeiou"
CONS = "bcdfghjklmnpqrstvwxyz"
VALID = re.compile(r"[a-z0-9._-]{1,32}")
# Original, short definitions; a built-in curated vocabulary rather than a random syllable list.
_WORDS = """ace|a skilled person
act|a deed or performance
air|the gas we breathe
arc|a curved path
ash|powder left after burning
awe|wonder and respect
bay|a coastal inlet
bee|a pollinating insect
bow|a curved object
bud|an unopened flower
cat|a small feline
dew|morning moisture
dye|a coloring substance
elm|a kind of tree
era|a period of time
eye|organ of sight
fan|an admirer
fin|a swimming appendage
fir|an evergreen tree
fit|suited to a purpose
flit|to move lightly
fly|to move through the air
fog|low cloud
fox|a small wild canine
gem|a precious stone
glow|soft light
hue|a shade of color
ice|frozen water
ink|writing fluid
ivy|a climbing plant
jam|fruit preserve
jay|a kind of bird
jet|a fast stream
joy|great happiness
key|a means of access
kit|a set of tools
lab|a place for experiments
law|a rule of society
leaf|a plant's flat growth
leo|a constellation
lid|a cover
lit|illuminated
lore|traditional knowledge
lot|a group or quantity
low|near the ground
map|a representation of a place
may|a spring month
mew|a soft cat sound
mix|to combine
moon|a natural satellite
moss|a small green plant
mud|wet earth
nap|a short sleep
net|a woven mesh
new|recently made
nod|a small head movement
oak|a strong tree
oar|a rowing tool
orb|a sphere
ore|mineral-bearing rock
owl|a nocturnal bird
pad|a soft cushion
pal|a companion
paw|an animal foot
pea|a small green seed
pet|a companion animal
pie|a baked dish
pin|a small fastening tool
pod|a seed case
pop|a short sharp sound
prism|a light-splitting solid
ray|a beam of light
red|a primary color
reef|a ridge beneath water
rim|an outer edge
row|a line of things
run|to move quickly
rye|a cereal grain
sea|a large body of salt water
seed|a plant's starting point
sky|the space above Earth
snow|frozen crystals
sol|the sun
spa|a place for rest
star|a luminous celestial body
sun|our nearest star
tau|a Greek letter
tea|a brewed drink
tide|rise and fall of the sea
top|the highest part
toy|an object for play
urn|a decorative vessel
use|to put into action
van|a cargo vehicle
vat|a large vessel
vet|an animal doctor
vex|to puzzle or annoy
wax|a moldable substance
web|an interconnected network
wet|covered with water
win|to succeed
wit|clever humor
zen|a tradition of meditation
aero|relating to air
aide|a helper
aloe|a succulent plant
aqua|a blue-green color
arch|a curved structure
aura|a distinctive atmosphere
bark|a tree's outer layer
beam|a shaft of light
bear|a large mammal
bell|a ringing instrument
bird|a feathered animal
blue|a cool color
bold|courageous or striking
bolt|a flash or fastener
bond|a connection
bore|to make a hole
bowl|a round container
breeze|a gentle wind
brim|an upper edge
bush|a woody shrub
calm|peaceful stillness
cape|a headland or cloak
card|a small stiff sheet
cave|a hollow in rock
cell|a small biological unit
charm|an appealing quality
clay|fine-grained earth
cloud|floating water droplets
coal|a carbon-rich rock
coil|a wound spiral
core|the central part
cove|a small sheltered bay
crux|the central point
dawn|first morning light
deer|a hoofed animal
dell|a small valley
dove|a kind of bird
drift|slow movement
dusk|evening twilight
echo|a reflected sound
edge|a boundary
epic|a heroic tale
fern|a leafy plant
film|a thin layer or movie
fire|heat and light from burning
fish|an aquatic vertebrate
flame|visible burning gas
flow|steady movement
flux|continuous change
foam|a mass of bubbles
fold|a bend or crease
font|a typeface
fore|toward the front
fowl|a bird
free|not constrained
frost|a layer of ice crystals
fuel|a source of energy
gale|a strong wind
game|an activity with rules
gate|an opening in a barrier
gear|a toothed wheel
gift|something given
gilt|a thin golden layer
glen|a narrow valley
gold|a precious yellow metal
golf|a sport played with clubs
grain|a tiny particle or seed
gray|a neutral color
grid|a network of lines
grin|a broad expression of joy
gull|a seabird
halo|a ring of light
harp|a stringed instrument
haze|a misty atmosphere
heir|a successor
helm|a steering position
herb|a useful aromatic plant
hero|a courageous person
hike|a long walk
hill|raised land
hive|a home for bees
hope|expectation of good
horn|a projecting structure
hush|quietness
icon|a recognizable symbol
idea|a thought or concept
iris|a flowering plant
isle|an island
jade|a green gemstone
jazz|a musical genre
jolt|a sudden movement
keen|eager or sharp
kelp|a large seaweed
kite|a wind-borne toy
kiwi|a fruit or bird
knot|a tied loop
lace|an open patterned fabric
lake|an inland body of water
lamp|a source of light
lane|a narrow road
lava|molten rock at the surface
leap|a jump
lens|an optical element
lift|to raise
lily|a flowering plant
lime|a citrus fruit
line|a narrow mark
link|a connection
lion|a large feline
loft|an upper room
loom|a weaving machine
loop|a closed curve
luck|chance fortune
luma|brightness information
lune|a crescent-shaped area
lynx|a wild feline
mare|a female horse
maze|a complex set of paths
mend|to repair
mesh|an interlaced structure
mesa|a flat-topped landform
mild|gentle in degree
mint|an aromatic herb
mire|wet muddy ground
mist|fine water droplets
moat|a surrounding ditch
mode|a way of operating
mole|a burrowing mammal
muse|a source of inspiration
myth|a traditional story
navy|a maritime force
neon|a noble gas
nest|a bird's home
node|a point in a network
noir|a dark dramatic style
note|a brief written message
nova|a stellar brightening
opal|an iridescent gemstone
open|not closed
opus|a creative work
orca|a large ocean dolphin
oval|an elongated circle
pace|rate of movement
page|a leaf of a book
palm|a tropical tree
path|a route
peak|a summit
pear|a sweet fruit
peat|partly decayed vegetation
pine|an evergreen tree
pike|a freshwater fish
plan|an intended course
plum|a stone fruit
poem|a literary composition
pole|a long upright piece
pond|a small body of water
pore|a tiny opening
port|a harbor
pose|a position
pour|to cause liquid to flow
pure|unmixed or clean
quay|a waterside platform
quiz|a short test
rain|water falling from clouds
ramp|a sloping surface
rare|uncommon
reed|a tall marsh plant
rely|to depend on
rest|a period of relaxation
rift|a split or gap
ring|a circular band
rise|to move upward
road|a route for travel
roam|to wander
rock|solid mineral matter
role|a part or function
root|a plant's underground base
rose|a flowering shrub
ruby|a red gemstone
rune|an ancient written symbol
rush|rapid movement
rust|oxidized iron
sage|a wise person or herb
sail|a wind-catching sheet
salt|an edible mineral
sand|small mineral grains
seal|a marine mammal
seek|to search for
sere|dry or withered
shed|a small building
shin|front of the lower leg
silk|a smooth natural fiber
silo|a storage tower
sing|to make musical sounds
site|a place or location
skin|an outer covering
slab|a flat thick piece
slip|to glide
soar|to fly high
soil|earth for growing plants
song|a musical composition
soul|inner character
soup|a liquid food
span|a distance across
spin|to rotate
spot|a small mark
spry|lively and agile
stag|a male deer
stem|a plant's main stalk
stow|to put away
surf|breaking waves
swan|a large waterbird
sync|to coordinate in time
tale|a story
tame|gentle or domesticated
tarn|a small mountain lake
teal|a blue-green color
tent|a portable shelter
term|a word or defined period
tile|a thin flat covering
tilt|to lean
time|the progression of events
tone|a quality of sound
torn|split or ripped
toss|to throw lightly
tour|a journey through places
tree|a woody plant
trek|a long journey
trim|to cut neatly
trio|a group of three
turf|a layer of grass and soil
twig|a small branch
vale|a valley
veil|a light covering
vein|a vessel or mineral seam
vent|an opening for air
verb|a word describing action
vibe|a general atmosphere
vine|a climbing plant
void|empty space
volt|a unit of electric potential
vote|a formal choice
wade|to walk in water
wake|a trail behind a vessel
wall|a vertical barrier
wand|a slender rod
warm|moderately hot
warp|to twist or distort
wave|a traveling disturbance
wavy|having repeated curves
ways|methods or paths
well|a shaft for water
west|a cardinal direction
whim|a sudden idea
wild|untamed
will|determination
wind|moving air
wing|a flight appendage
wipe|to clean by rubbing
wire|a thin metal strand
wise|showing good judgment
wish|a hope or desire
wisp|a thin strand
wolf|a wild canine
wood|tree material
word|a unit of language
wren|a small songbird
yarn|spun fiber
yew|an evergreen tree
yoga|a movement and meditation practice
zeal|great enthusiasm
acorn|seed of an oak
adore|to cherish
amber|fossilized tree resin
angel|a spiritual messenger
apple|a round fruit
atlas|a collection of maps
aural|relating to hearing
basil|an aromatic herb
beach|a shore
birch|a kind of tree
blaze|a bright flame
bloom|a flower
blush|a flush of color
brave|showing courage
brook|a small stream
brush|a bristled tool
cairn|a stack of stones
cedar|an evergreen tree
chime|a ringing sound
chord|notes sounded together
cliff|a steep rock face
coral|a marine organism
crane|a long-legged bird
creek|a small stream
crest|the highest point
daisy|a flowering plant
delta|a river-mouth landform
dream|a sleeping image or aspiration
eagle|a large bird of prey
earth|our planet or soil
ember|a glowing piece of wood
fable|a short instructive story
facet|one side of a gem
fairy|a mythical being
feast|a celebratory meal
flair|distinctive style
flora|plant life
flute|a wind instrument
focus|a point of attention
forge|a place for shaping metal
fresh|recent or clean
front|the forward part
fruit|a seed-bearing plant part
gleam|a brief shine
glide|smooth movement
glyph|a written symbol
grace|elegance of movement
grove|a small group of trees
haven|a place of safety
hazel|a tree or brown-green color
heart|the central part
heron|a long-legged waterbird
honey|sweet bee-made food
ivory|a pale creamy color
jewel|a precious ornament
koala|an Australian marsupial
larch|a coniferous tree
laser|a narrow light beam
light|visible radiant energy
lilac|a flowering shrub
lotus|an aquatic flower
lumen|a unit of luminous flux
lunar|relating to the moon
maple|a deciduous tree
marsh|wet grassy land
melon|a sweet fruit
merit|deserving quality
metal|a conductive material
mirth|joyful amusement
mural|a wall painting
music|organized sound
nacre|mother-of-pearl
nexus|a central connection
night|the dark part of a day
noble|honorable
north|a cardinal direction
oasis|a fertile desert place
ocean|a vast body of salt water
olive|a small fruit
onyx|a banded gemstone
orbit|a curved celestial path
otter|an aquatic mammal
paint|a coloring material
pearl|a rounded mollusk gem
petal|part of a flower
piano|a keyboard instrument
pilot|a person who guides a craft
pivot|a turning point
plain|simple or flat land
plume|a feather or rising column
poise|balanced composure
poppy|a flowering plant
pulse|a rhythmic beat
quill|a feather pen
raven|a large black bird
realm|a domain
ridge|a long raised crest
river|a natural flowing stream
robin|a small bird
royal|relating to a sovereign
sable|a kind of marten
salve|a soothing ointment
satin|a smooth fabric
scale|a series of steps or units
scent|a smell
shade|shelter from light
shell|a hard outer covering
shore|the edge of water
sight|the sense of seeing
slate|a fine-grained rock
solar|relating to the sun
sound|audible vibration
spark|a tiny glowing particle
spice|an aromatic seasoning
spore|a reproductive cell
sprig|a small stem
spray|a shower of droplets
stilt|a long supporting pole
stone|a piece of rock
storm|severe weather
sugar|a sweet substance
swirl|a spiraling movement
table|a flat-topped surface
thorn|a sharp plant projection
tiger|a large striped feline
trace|a small sign
trail|a path or track
trill|a rapid sequence of notes
trust|confidence in reliability
ultra|beyond the ordinary
union|a joining together
unity|the state of being one
vapor|gas from a liquid
vault|an arched chamber
venom|a toxin made by an animal
verge|an edge or border
verse|a line of poetry
vigor|energy and strength
viola|a stringed instrument
vivid|bright and clear
voice|sound produced by speaking
waltz|a dance in triple time
water|a transparent liquid
weave|to interlace threads
wheat|a cereal grain
whale|a large marine mammal
widen|to become wider
witch|a figure in folklore
world|the earth or a realm
worth|value or merit
youth|early life
zebra|a striped equine
zephyr|a gentle breeze
cinder|a small burnt fragment
quartz|a crystalline mineral
willow|a kind of tree
silver|a precious gray metal
velvet|a soft fabric
aurora|a natural polar light display
meadow|a grassy field
forest|a large area of trees
harbor|a sheltered port
cosmos|the universe
ripple|a small wave
beyond|farther than
wonder|a sense of amazement
wander|to move without a fixed route
cascade|a falling series of water
horizon|the apparent edge of the sky
solstice|a seasonal solar turning point
evergreen|a plant retaining leaves year-round"""
WORDS = dict(line.split("|", 1) for line in _WORDS.splitlines())

PRESETS = [
 ("random3","Random 3c","Three letters or digits"),
 ("random4","Random 4c","Four letters or digits"),
 ("random5","Random 5c","Five letters or digits"),
 ("letters3","3 letters","a–z only"),
 ("letters4","4 letters","a–z only"),
 ("words35","Words · 3–5","Real words with meanings"),
 ("digits3","3 digits","000–999"),
 ("digits4","4 digits","0000–9999"),
 ("digits5","5 digits","00000–99999"),
 ("mixed4","4c alphanumeric","At least one letter and digit"),
 ("doubles","4c doubles","aabb · vvss"),
 ("dotsuffix","4c dot suffix","akk."),
 ("triples","4c triples","aaae · xbbb"),
 ("underscore","4c underscore","abc_ · x_yz"),
 ("vowel","4c vowel flow","baki · iral"),
 ("palindrome","4c palindrome","abba"),
 ("turbo","4c random · fast generation","Local generation only"),
 ("dictionary","Dictionary words","Real words at chosen length"),
 ("import","Names.txt / pasted names","Use an existing list"),
 ("pattern","Custom pattern","? = letter, # = digit, * = either"),
 ("custom","Custom letters + digits","Choose exact character counts"),
 ("wordmix","Meaningful word + digits","Choose word length and number count"),
]
PRESET_IDS = {item[0] for item in PRESETS}

def valid_name(name):
    return isinstance(name, str) and bool(VALID.fullmatch(name))

def clean_names(text):
    if not isinstance(text, str):
        raise ValueError("Paste names as text.")
    values = re.split(r"[\s,]+", text.lower())
    return list(dict.fromkeys(n.lstrip("@") for n in values if valid_name(n.lstrip("@"))))

def number(obj, name, default, lo, hi):
    value = obj.get(name, default)
    try:
        value = int(value)
    except (ValueError, TypeError):
        raise ValueError(f"{name} must be a whole number.")
    if not lo <= value <= hi:
        raise ValueError(f"{name} must be between {lo} and {hi}.")
    return value

def sample_space(alphabet, width, count):
    size = len(alphabet) ** width
    # Avoid enormous ranges: for short presets sample unique integer indexes exactly.
    if size <= 10**15:
        def unpack(index):
            chars = []
            for _ in range(width):
                index, remainder = divmod(index, len(alphabet))
                chars.append(alphabet[remainder])
            return "".join(reversed(chars))
        return [unpack(i) for i in random.sample(range(size), min(count, size))]
    return unique_random(lambda: "".join(random.choices(alphabet, k=width)), count)

def unique_random(make, count):
    result = {}
    for _ in range(max(100, count * 40)):
        result[make()] = None
        if len(result) >= count:
            break
    return list(result)

def shuffled(chars):
    chars = list(chars)
    random.shuffle(chars)
    return "".join(chars)

def generate(cfg):
    mode = cfg.get("mode", "random4")
    if mode not in PRESET_IDS:
        raise ValueError("Choose a valid generator.")
    count = number(cfg, "count", 50, 1, 5000)
    length = number(cfg, "length", 4, 0 if mode == "custom" else 1, 32)
    digits = number(cfg, "digits", 1, 0, 32)
    descriptions = {}
    if mode in ("random3","random4","random5","letters3","letters4","digits3","digits4","digits5","turbo"):
        if mode == "turbo":
            names = sample_space(ALNUM, 4, count)
        else:
            names = sample_space(LETTERS if mode.startswith("letters") else DIGITS if mode.startswith("digits") else ALNUM, int(mode[-1]), count)
    elif mode in ("words35", "dictionary", "wordmix"):
        pool = [w for w in WORDS if (3 <= len(w) <= 5 if mode == "words35" else len(w) == length)]
        if not pool:
            raise ValueError("No built-in words of that length. Pick a different length or import a list.")
        if mode == "wordmix":
            if length + digits > 32:
                raise ValueError("Total length must be 32 or less.")
            if digits == 0:
                names = random.sample(pool, min(count, len(pool)))
            else:
                names = unique_random(lambda: random.choice(pool) + "".join(random.choices(DIGITS, k=digits)), count)
            descriptions = {n: WORDS[n[:length]] for n in names}
        else:
            names = random.sample(pool, min(count, len(pool)))
            descriptions = {n: WORDS[n] for n in names}
    elif mode == "mixed4":
        names = unique_random(lambda: shuffled(random.choice(LETTERS)+random.choice(DIGITS)+"".join(random.choices(ALNUM,k=2))), count)
    elif mode == "doubles":
        pairs = [a+a+b+b for a,b in itertools.permutations(LETTERS,2)]
        names = random.sample(pairs, min(count,len(pairs)))
    elif mode == "triples":
        pairs = [s for a,b in itertools.permutations(LETTERS,2) for s in (a*3+b,b+a*3)]
        names = random.sample(pairs, min(count,len(pairs)))
    elif mode == "palindrome":
        pairs = [a+b+b+a for a,b in itertools.product(LETTERS,repeat=2)]
        names = random.sample(pairs,min(count,len(pairs)))
    elif mode == "dotsuffix":
        names = [n+"." for n in sample_space(LETTERS,3,count)]
    elif mode == "underscore":
        def make():
            letters = list(random.choices(LETTERS,k=3))
            letters.insert(random.randrange(4), "_")
            return "".join(letters)
        names = unique_random(make,count)
    elif mode == "vowel":
        def make():
            sets = (CONS,VOWELS,CONS,VOWELS) if random.randrange(2) else (VOWELS,CONS,VOWELS,CONS)
            return "".join(random.choice(s) for s in sets)
        names = unique_random(make,count)
    elif mode == "custom":
        if not 1 <= length + digits <= 32:
            raise ValueError("Letters plus digits must total 1–32.")
        names = unique_random(lambda: shuffled(random.choices(LETTERS,k=length)+random.choices(DIGITS,k=digits)),count)
    elif mode == "pattern":
        pattern = str(cfg.get("pattern", "")).lower()
        if not re.fullmatch(r"[a-z0-9._?*#-]{1,32}",pattern):
            raise ValueError("Pattern: use ? for letters, # for digits, * for either, or literal a-z, 0-9, . _ -.")
        sets = [{"?":LETTERS,"#":DIGITS,"*":ALNUM}.get(c,c) for c in pattern]
        names = unique_random(lambda: "".join(random.choice(s) for s in sets),count)
    else:
        names = clean_names(cfg.get("names",""))[:count]
        if not names:
            raise ValueError("Import or paste at least one valid username.")
    return [{"name":n,"meaning":descriptions.get(n,WORDS.get(n,""))} for n in names]
