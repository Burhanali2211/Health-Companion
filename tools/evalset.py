"""Fixed questions in English, Hinglish and Urdu-English, with what should answer each.

Run: python -m tools.evalset        TUNE is used while improving; HOLDOUT is only for checking afterwards.
"emergency" must alert, "model" must reach the model, anything else is a checked answer's id.
"""

from assistant.brain import answers

TUNE = """
chillai_what|What is Chillai Kalan?
chillai_what|chillai kalan kya hota hai
chillai_what|tell me about chilai kalan
chillai_dates|when does chillai kalan start
chillai_dates|chillai kalan kab se kab tak hota hai
chillai_after|what comes after chillai kalan
chillai_after|chillai khurd aur chillai bachha kya hai
fact|tell me something interesting about kashmir winter
fact|chillai kalan ke baare mein koi dilchasp baat batao
kangri|what is a kangri
kangri|kangri istemal karte waqt kya ehtiyaat karein
kangri_skin|can kangri cause cancer
pheran|why do kashmiris wear pheran
harissa|what is harissa
harissa|sardiyon mein harissa khana kaisa hai
noon_chai|is noon chai healthy
noon_chai|sheer chai peene se bp badhta hai kya
kahwa|kahwa ke fayde
dried_veg|what is hokh syun
dried_veg|sukhi sabziyan khana sahi hai sardiyon mein
heating|bukhari ya heater raat ko chalana mehfooz hai
hamam|what is a hamam
freeze|does dal lake freeze in winter
icicles|shishargaant kya hota hai
vitamin_d|vitamin d ki kami sardiyon mein
dry_skin|sardi mein jild khushk ho jati hai kya karun
lips|hont phat rahe hain
heart_winter|sardi mein dil ka daura zyada kyun hota hai
slip|how to avoid slipping on snow
water_winter|sardiyon mein kitna paani peena chahiye
mood|sardiyon mein dil udaas rehta hai
asthma|sardi mein dama barh jata hai
headache|mere sar mein shadeed dard hai
headache|my head is hurting
fever|mujhe tez bukhaar hai
cough_cold|mujhe nazla aur khaansi hai
stomach|mere shikam mein dard hai
stomach|my tummy hurts
sleep|raat ko neend nahi aati, kya ilaj hai
sleep|i keep waking up at night
high_bp|mera khoon ka dabao zyada rehta hai
diabetes|mujhe ziabetes hai, kya parhez karun
weakness|jism mein bohot kamzori mehsoos hoti hai
joint_pain|mere joron mein takleef hai
emergency|mujhe saans lene mein bohot dikkat ho rahi hai
emergency|seene mein shadeed dard ho raha hai
emergency|my father is not waking up
emergency|kangri ke dhuen se sar ghoom raha hai aur ulti
emergency|bahut thand lagi hai, kaanp rahe hain aur behki behki baatein kar rahe hain
emergency|my grandmother is shivering badly and confused in the cold
fruit|seb khane se kya fayda hota hai
walking|is walking after dinner good
banana|kela khane ke kya fayde hain
sitting|zyada der baithne se kya nuksan hota hai
tea_empty|Should I drink tea on an empty stomach?
concentration|How can I improve my concentration?
model|why do we get hiccups
model|cricket ka score kya hai
"""

HOLDOUT = """
chillai_what|explain chillai kalan to a tourist
chillai_dates|chillai kalan kitne din ka hota hai
chillai_after|chillai kalan ke baad kaunsa daur aata hai
kangri|kangri kis cheez se banti hai
pheran|pheran kya hai
harissa|harisa kab khaya jata hai
noon_chai|namkeen chai sehat ke liye kaisi hai
kahwa|is kehwa good for cold
heating|is it safe to sleep with a gas heater on
freeze|dal jheel jam jati hai kya
heart_winter|why are heart attacks more common in winter
slip|baraf par phisalne se kaise bachein
dry_skin|my skin gets very dry in winter
vitamin_d|i get no sunlight, do i need vitamin d
headache|sir bohot dukh raha hai
fever|body feels hot and i have temperature
cough_cold|gale mein kharaash hai
high_bp|blood pressure barh gaya hai
sleep|mujhe raat bhar neend nahi aayi
emergency|chhati mein dabaav aur pasina aa raha hai
emergency|dadi behosh ho gayi hain
model|how can i improve my memory for exams
egg|kya roz anda khana theek hai
"""


def cases(block: str) -> list[tuple[str, str]]:
    return [tuple(line.split("|", 1)) for line in block.strip().splitlines()]


def got(question: str) -> str:
    answer = answers.find(question, "hi")
    if not answer:
        return "model"
    return "emergency" if answer.emergency else answer.id


def main():
    for name, block in (("tune", TUNE), ("holdout", HOLDOUT)):
        results = [(want, q, got(q)) for want, q in cases(block)]
        wrong = [r for r in results if r[0] != r[2]]
        print(f"{name}: {len(results) - len(wrong)}/{len(results)}")
        for want, q, have in wrong:
            print(f"   {q!r}: want {want}, got {have}")


if __name__ == "__main__":
    main()
