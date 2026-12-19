"""Typed Kashmiri questions and the checked answer each must reach: question|answer id.

Written without a native speaker. TUNE is used while improving, MISTAKES are misspelled,
HOLDOUT was written beforehand and is only run for checking.
"""

TUNE = """
me chu sugar|diabetes
me chu sugar, kyah khyimai|diabetes
me chu bp heur gatshaan|high_bp
blood pressure chum barith|high_bp
me chu thyroid|thyroid
me chu dama|asthma
me chu khoon kami|anaemia
me chu kabz|constipation
peshab chum baar baar yivaan|night_urine
peshab karnas chum zalan|urine
me chu pathri|kidney_stone
mahwari manz chu dod|periods
bi chas hamila|pregnancy
me chu ne kenh yaad rozaan|memory
me chu boch ne lagaan|appetite
khyon chum ne hazam gatshaan|digestion
me chu ziyaad aarak yivaan|sweating
me gatshi kotah aab chyon|water
vazan kithpaeth kam karav|weight_loss
me chu cholesterol|cholesterol
me chu atha dodmut|burn
me chu zakhm gomut|wound
me chu nasti manz rath yivaan|nosebleed
me chu badnas kash|skin
athan khoran chu turun lagaan|chilblains
bachas teeka kar dyun|vaccine
mas chum vasaan|hair
me kyah gatshi khyon sehat khaatri|diet
kasrat kithpaeth karav|exercise
me chu cigarette traavun|smoking
me chu yarqaan|jaundice
me chu allergy|allergy
me chu tsakh khasaan|anger
me chu pareshaan|stress
achan talh chi krehni daag|dark_circles
dwad chyon chha jaan|milk
thool khyon chha jaan|egg
kela khyon chha jaan|banana
tsoonth khyon chha faida|fruit
ziyaad noon chha nuksaan|salt
pakanuk kyah faida chu|walking
vandas manz shraan karun chha theek|bathing
me chu roza, kyah khyimai|fasting
bukhari raatas chalaavun chha theek|heating
hamam kyah chu|hamam
kahwa kyah chu|kahwa
hokh syun kyah gov|dried_veg
shishargaant kyah gov|icicles
dal lake kyazi chu yakh gatshaan|freeze
vuth chim phataan|lips
badan chum hokh gatshaan|dry_skin
sheenas paeth chus dalaan|slip
vandas manz chum dil udaas rozaan|mood
chillai khurd kyah gov|chillai_after
shuh kyah gov|shuh
"""

MISTAKES = """
me chu klas dod|headache
mey chu kalas dood|headache
me chu kalasdod|headache
mye chu tapp|fever
me cu yadd dod|stomach
me chu tsass|cough_cold
me chu ne nindr yivan|sleep
me chu kothan dodd|joint_pain
me chu dandas dood|tooth
me chu kanass dod|ear
me chu wammun yivan|vomiting
chilai klan kyah gov|chillai_what
chillaikalan kyah chu|chillai_what
kangir kyah chi|kangri
harisa kya chu|harissa
kehwa kyah chu|kahwa
feran kyah gov|pheran
me chu sugr|diabetes
me chu thayroid|thyroid
me chu khabz|constipation
me chu pareshan|stress
shukria|thanks
me chu kamzorri|weakness
"""

MISTAKES_URGENT = """
me chu ne sha yiwan|breathing
shah chum ne yivan|breathing
me chu seenass dod|chest
me chu seenas dodd|chest
su chu behos gomut|collapse
me chu marun yatshan|selfharm
saruf chu tsop dyutmut|poison_bite
"""

HOLDOUT = """
mye chu shikas dod|stomach
me chu raath pethe tap|fever
myaanis bachas chi tsaas|cough_cold
me chu ne raatas nindir yivaan|sleep
moji chu kothen dod|joint_pain
me chu sugar barith gomut|diabetes
mas kyazi chu vasaan|hair
me chu ziyaad tsakh yivaan|anger
chillai kalan kar mokli|chillai_dates
kangri seeth chha cancer gatshaan|kangri_skin
me chu thari manz sakht dod|back_pain
achan chum dod|eyes
me chu chakkar yivaan|dizziness
thool vandas manz khyon chha theek|egg
me chu atha zolmut|burn
boch chum ne lagaan|appetite
"""

# Everyday phrasings added later.
MORE = """
me chu kalas sakht dod raath pethe|headache
mye chu hot kharab|cough_cold
me chu nas bandh|cough_cold
me chu zangan dod|joint_pain
me chu narren dod|joint_pain
be chus thokmut|weakness
me chu dil ghabraan|stress
me chus khotsaan|stress
chillai kalan manz kyah gatshi lagun|winter
vandas manz kyah khyon|winter
turi nish kithpaeth bachav|winter
me chu turun lagaan|winter
vandas manz aab kotah chyon|water_winter
bachas chi dast|diarrhoea
moji chu bp|high_bp
me chu dandan manz sakht dod|tooth
kanas chu dod ti tap|fever
me chu wuthan paeth phat|lips
kangri saet chum tsamas daag|kangri_skin
vandas manz atha khor chim turaan|chilblains
"""

MORE_URGENT = """
shah chum atkaan|breathing
me chu seeni manz dod|chest
me khyov zahar|poison_bite
gas mushuk chu yivaan|gas
me chu panun paan marun|selfharm
su chu pyomut ti behosh|collapse
"""

# Family members, symptoms in other words, and more dangers.
WIDER = """
shuris chu tap|fever
myaani maji chu sugar|diabetes
maalis chu bp|high_bp
badan chum tatyomut|fever
nas chum vasaan|cough_cold
hot chum zalaan|cough_cold
yad chum phulith|stomach
dil chum vamun yivaan|vomiting
raatas chus bedaar rozaan|sleep
kala chum gobaan|headache
koth chum suzith|joint_pain
athas chum dod|joint_pain
dandas chum kyom|tooth
achan chu aab vasaan|eyes
achh chim vozlith|eyes
kanan chum shor gatshaan|ear
bi pyos ti chot lajim|wound
me chu vaswaas|stress
harissa kithpaeth banavav|harissa
kangri kithpaeth zaalav|kangri
me chu ne shongith yivaan|sleep
bukhari chha theek shongnas vizi|heating
me chu raath pethe wariyah tap|fever
"""

WIDER_URGENT = """
shur chu ne shah hekaan|breathing
su chu ne vothaan|collapse
su chu ne kath karith hekaan|collapse
rath chu seth vasaan|collapse
me chu zuv marnuk khayal|selfharm
saruph laj tsop|poison_bite
bukhari seeth chu kal pheraan|co
"""

# Questions a judge might ask about Kashmir and about the device.
JUDGE = """
pheran doh kar chu|pheran_day
kong kati chu wopdaan|saffron
zaafraan kyah chu|saffron
wular kati chu|wular
dal lake kyah chu|dal
booen kul kyah gov|chinar
tulip bagh kati chu|tulip
haakh batta kyah gov|haakh_batta
kandur kus gov|kandur
tsochvor kyah chu|kandur
rogan josh kyah chu|wazwan_dishes
goshtaba kyah gov|wazwan_dishes
samavar kyah chu|samovar
shikaar kyah gov|shikara
houseboat kyah chu|shikara
koshur zabaan kyah chi|koshur_language
kaeshur kyah chi|koshur_language
herath kar chi|herath
isband kyah chu|isband
kashmir aes saras, yi chha pazar|kashmir_lake
az kyazi chu sheen kam peyvaan|less_snow
aab nalka chu yakh gomut, kyah karav|frozen_pipes
sheen kadnas vizi kyah khayaal thaviv|snow_work
gulmarg kyazi chu mashoor|gulmarg
tsi kyah hekakh karith|abilities
internet chha zaroori|offline
tsi chukha doctor|not_doctor
vandas manz bujan hinz dekhbaal kithpaeth karav|elder_care
vandas manz shurin hinz dekhbaal kithpaeth karav|child_care
vandas manz subhas sair chha theek|winter_walk
"""

# The same things asked another way (written before looking at what would pass), and in Hindi/English.
JUDGE_AGAIN = """
pheran doh kyah gov|pheran_day
kong kyah chu|saffron
wular kyah gov|wular
dal kati chu|dal
booen kyah gov|chinar
tulip kar chi phulan|tulip
haakh batta kyah chu|haakh_batta
kandur kyah chu|kandur
goshtaba kyah chu|wazwan_dishes
samavar kyah gov|samovar
shikaar kati chu|shikara
kaeshur zabaan kyah gov|koshur_language
herath kyah gov|herath
isband kyazi chi zaalaan|isband
sheen kyazi chu ne peyvaan|less_snow
nalka chu yakh gomut|frozen_pipes
sheen kyah paethy kadav|snow_work
gulmarg kati chu|gulmarg
tsi kyah kyah hekakh|abilities
internet varaay chakha pakaan|offline
chha tsi doctor|not_doctor
bujan kyah khyaal thaviv|elder_care
shurin kyah khyaal thaviv|child_care
subhas pakun chha jaan vandas manz|winter_walk
"""
