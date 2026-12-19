"""What the coach adds while you exercise: a tip for each move and advice at the end.

Kashmiri is not yet checked by a native speaker, and the advice not by a health worker.
"""

# move: (Urdu in Roman letters, the same for the Hindi voice, English, Kashmiri for the voice clip)
TIPS = {
    "Neck turns": ("Gardan par zor na dein, aaram se saans lete rahein.", "गर्दन पर ज़ोर न दें, आराम से सांस लेते रहें।",
                   "Do not force your neck. Keep breathing easily.", "گَردنہِ زور مہ دِیو، وارٕ وارٕ شاہ ہیٚوان روٗزِو۔"),
    "Neck side stretch": ("Halka khinchaav mehsoos ho, dard nahin. Saans na rokein.", "हल्का खिंचाव महसूस हो, दर्द नहीं। सांस न रोकें।",
                          "Feel a gentle stretch, never pain. Do not hold your breath.", "لوٚت لَمُن باسہِ، دود نہٕ۔ شاہ مہ رُکٲوِو۔"),
    "Shoulder shrugs": ("Kandhe chhodte waqt poora dheela karein.", "कंधे छोड़ते वक़्त पूरा ढीला करें।",
                        "Let your shoulders drop fully each time.", "پھیٚکۍ والنہٕ وِزِ کٔرِو پوٗرٕ ڈِھلہٕ۔"),
    "Shoulder rolls": ("Gola bada aur dheema banayein, haath dheele rakhein.", "गोला बड़ा और धीमा बनाएं, हाथ ढीले रखें।",
                       "Make big, slow circles and keep your arms loose.", "بٔڑۍ تہٕ وارٕ گول دٲیرٕ بَنٲوِو، اَتھٕ ڈِھلہٕ تھٲوِو۔"),
    "Chin tuck": ("Nazar saamne rakhein, sar neeche na jhukayein.", "नज़र सामने रखें, सर नीचे न झुकाएं।",
                  "Look straight ahead. Do not nod your head down.", "نَظَر برٛونٛٹھ کُن تھٲوِو، کَلہٕ بۄن مہ نَمرٲوِو۔"),
    "Chest opener": ("Kandhe peeche rakhein aur saans seene mein bharein.", "कंधे पीछे रखें और सांस सीने में भरें।",
                     "Keep your shoulders back and fill your chest with air.", "پھیٚکۍ پَتکُن تھٲوِو تہٕ سیٖنَس منٛز شاہ بٔرِو۔"),
    "Arm raises": ("Haath utne hi upar le jaayein jitna aaram se ho.", "हाथ उतने ही ऊपर ले जाएं जितना आराम से हो।",
                   "Lift only as high as is comfortable.", "اَتھٕ تیوٗتاہ تھوٚد نِیو یوٗتاہ آرام سان ہیٚکِو۔"),
    "Seated twist": ("Kamar se ghoomein, kulhe kursi par tike rahein.", "कमर से घूमें, कूल्हे कुर्सी पर टिके रहें।",
                     "Turn from the waist and keep your hips on the chair.", "کَمرِ سۭتۍ پھیٖرِو، کُرسی پٮ۪ٹھ ٹِکِتھ روٗزِو۔"),
    "Side bend": ("Aage ya peeche na jhukein, sirf ek taraf.", "आगे या पीछे न झुकें, सिर्फ़ एक तरफ़।",
                  "Bend only to the side, not forwards or back.", "صِرِف أکِس طرفَس نَمِو، برٛونٛٹھ یا پَتھ نہٕ۔"),
    "Overhead reach": ("Lambi saans lein aur reedh ko lamba karein.", "लंबी सांस लें और रीढ़ को लंबा करें।",
                       "Take a long breath and lengthen your back.", "زیوٗٹھ شاہ ہیٚیِو تہٕ تھَر سیٖدِ تھٲوِو۔"),
    "Back arch and round": ("Saans ke saath dheere dheere chalein.", "सांस के साथ धीरे धीरे चलें।",
                            "Move slowly, in time with your breath.", "شاہَس سۭتۍ سۭتۍ وارٕ وارٕ پٔکِو۔"),
    "Gentle forward bend": ("Sar chakraye to foran seedhe ho jaayein.", "सर चकराए तो फ़ौरन सीधे हो जाएं।",
                            "If you feel dizzy, sit up straight away.", "کَلہٕ پھیٖرِ تہٕ فوراً سیوٚد بِہِو۔"),
    "Shoulder blade squeeze": ("Kandhe upar na uthayein, bas peeche dabayein.", "कंधे ऊपर न उठाएं, बस पीछे दबाएं।",
                               "Do not lift your shoulders. Just squeeze back.", "پھیٚکۍ تھوٚد مہ تُلِو، صِرِف پَتکُن دِباوِو۔"),
    "Knee straightening": ("Jaangh ko kas kar rakhein aur ghutne ko jhatka na dein.", "जांघ को कस कर रखें और घुटने को झटका न दें।",
                           "Tighten your thigh and do not jerk the knee.", "کوٹھَس جھَٹکہٕ مہ دِیو، وارٕ وارٕ سیوٚد کٔرِو۔"),
    "Seated march": ("Peeth seedhi rakhein, haath bhi saath hila sakte hain.", "पीठ सीधी रखें, हाथ भी साथ हिला सकते हैं।",
                     "Sit tall. You can swing your arms too.", "تھَر سیٖدِ تھٲوِو، اَتھٕ تہِ ہیٚکِو سۭتۍ ہِلٲوِتھ۔"),
    "Heel and toe raises": ("Dono pair ek saath, lay mein karein.", "दोनों पैर एक साथ, लय में करें।",
                            "Move both feet together in a steady rhythm.", "دۄشوَے کھۄر أکۍ سۭتۍ تہٕ وارٕ وارٕ تُلِو۔"),
    "Sit and stand": ("Zaroorat ho to mez ya kursi ko pakad lein.", "ज़रूरत हो तो मेज़ या कुर्सी को पकड़ लें।",
                      "Hold a table or the chair if you need to.", "ضرورَت آسہِ تہٕ میز یا کُرسی رٔٹِو۔"),
    "Ankle circles": ("Sirf takhna ghumayein, poora pair nahin.", "सिर्फ़ टख़ना घुमाएं, पूरा पैर नहीं।",
                      "Move only the ankle, not the whole leg.", "صِرِف گۄڈ پھِرٲوِو، پوٗرٕ زَنٛگ نہٕ۔"),
    "Back of leg stretch": ("Peeth gol na karein, kulhe se jhukein.", "पीठ गोल न करें, कूल्हे से झुकें।",
                            "Keep your back flat and lean from the hips.", "تھَر گول مہ کٔرِو، وارٕ وارٕ برٛونٛٹھ نَمِو۔"),
    "Knee hug": ("Kandhe dheele rakhein aur saans chhodte hue kheenchein.", "कंधे ढीले रखें और सांस छोड़ते हुए खींचें।",
                 "Relax your shoulders and draw in as you breathe out.", "پھیٚکۍ ڈِھلہٕ تھٲوِو تہٕ شاہ ترٛاوان لٔمِو۔"),
    "Palm press": ("Hatheliyan zor se jodein, phir aaram dein.", "हथेलियां ज़ोर से जोड़ें, फिर आराम दें।",
                   "Press the palms firmly, then relax.", "اَتھٕ زورٕ سان مِلٲوِو، پَتہٕ آرام دِیو۔"),
    "Look far away": ("Baar baar palkein jhapkayein, aankhein namm rahengi.", "बार बार पलकें झपकाएं, आंखें नम रहेंगी।",
                      "Blink often to keep your eyes moist.", "بار بار أچھَن ٹِم دِیو۔"),
    "Eye movements": ("Dheere karein. Aankh mein dard ho to band karke aaram dein.", "धीरे करें। आंख में दर्द हो तो बंद करके आराम दें।",
                      "Go slowly. If your eyes ache, close them and rest.", "وارٕ وارٕ کٔرِو۔ أچھَن دود آسہِ تہٕ بَنٛد کٔرِتھ آرام دِیو۔"),
    "Rest your eyes": ("Aankhon ko dabayein nahin, bas andhera dein.", "आंखों को दबाएं नहीं, बस अंधेरा दें।",
                       "Do not press on your eyes. Just give them darkness.", "أچھَن مہ دِباوِو، صِرِف گَٹہٕ آرام دِیو۔"),
    "Open and close hands": ("Sardi mein yeh ungliyon mein garmi laata hai.", "सर्दी में यह उंगलियों में गर्मी लाता है।",
                             "In the cold, this brings warmth to your fingers.", "وَندَس منٛز چھُ یہِ اونٛگجَن گَرمی دِوان۔"),
    "Wrist circles": ("Pehle ek taraf, phir doosri taraf ghumayein.", "पहले एक तरफ़, फिर दूसरी तरफ़ घुमाएं।",
                      "Circle one way, then the other.", "گۄڈٕ أکِس طرفَس، پَتہٕ بیٚیِس طرفَس پھِرٲوِو۔"),
    "Deep breathing": ("Saans pet tak le jaayein, kandhe dheele rakhein.", "सांस पेट तक ले जाएं, कंधे ढीले रखें।",
                       "Breathe down into your belly with loose shoulders.", "شاہ یَڈِ تام نِیو، پھیٚکۍ ڈِھلہٕ تھٲوِو۔"),
}

# cue: (Urdu shown, Hindi voice, English shown and spoken, Kashmiri)
CUES = {
    "soon": ("Tayyar, ab shuru hone wala hai.", "तैयार, अब शुरू होने वाला है।", "Get set, we are about to start.",
             "تَیار روٗزِو، وۄنۍ گژھہِ شروٗع۔"),
    "ten": ("Das second baaki, jaari rakhein.", "दस सेकंड बाक़ी, जारी रखें।", "Ten seconds left, keep going.",
            "دَہ سیٚکَنٛڈ باقٕے، جٲری تھٲوِو۔"),
    "last": ("Bas ho gaya, aaram se rukein.", "बस हो गया, आराम से रुकें।", "Almost done, slow down and stop.",
             "بَس مۄکلیٚیہِ، وارٕ وارٕ رُکِو۔"),
}

_END = ("Ab thoda paani piyein aur do ghante baad dobara karein. ", "अब थोड़ा पानी पियें और दो घंटे बाद दोबारा करें। ",
        "Now drink a little water and repeat in two hours. ", "وۄنۍ چیٚیِو آب تہٕ دۄن گَنٹَن پَتہٕ کٔرِو دُبارٕ۔ ")
# routine: what to do from now on
_NEXT = {
    "neck": ("Phone aankhon ke saamne rakhein. Haathon mein jhunjhunahat ho to doctor ko dikhayein.",
             "फ़ोन आंखों के सामने रखें। हाथों में झुनझुनाहट हो तो डॉक्टर को दिखाएं।",
             "Hold your phone at eye level. See a doctor if your hands tingle.",
             "فون أچھَن برٛونٛٹھ کَنہِ تھٲوِو۔ اَتھَن گَگرٲے آسہِ تہٕ ڈاکٹرس ہٲوِو۔"),
    "back": ("Bhaari wazan na uthayein aur der tak ek jagah na baithein. Dard tang tak jaaye to doctor ke paas jayein.",
             "भारी वज़न न उठाएं और देर तक एक जगह न बैठें। दर्द टांग तक जाए तो डॉक्टर के पास जाएं।",
             "Avoid heavy loads and long sitting. See a doctor if pain runs down your leg.",
             "گوٚب چیٖز مہ تُلِو۔ دود زَنٛگہِ تام گژھہِ تہٕ ڈاکٹرس نِش گٔژھِو۔"),
    "legs": ("Ghutnon ko garam rakhein. Sujan ya laali ho to doctor ko dikhayein.",
             "घुटनों को गर्म रखें। सूजन या लाली हो तो डॉक्टर को दिखाएं।",
             "Keep your knees warm. See a doctor if they swell or turn red.",
             "کوٹھۍ گَرٕم تھٲوِو۔ سُوَج آسہِ تہٕ ڈاکٹرس ہٲوِو۔"),
    "hands": ("Dastaane aur moze pehnein. Rang neela ya safed ho to doctor ke paas jayein.",
              "दस्ताने और मोज़े पहनें। रंग नीला या सफ़ेद हो तो डॉक्टर के पास जाएं।",
              "Wear gloves and socks. See a doctor if fingers turn blue or white.",
              "دَستانہٕ تہٕ موزٕ لٲگِو۔ رَنٛگ نیوٗل یا سفید گژھہِ تہٕ ڈاکٹرس نِش گٔژھِو۔"),
    "warmup": ("Garam kapde pehen lein taaki garmi bani rahe.", "गर्म कपड़े पहन लें ताकि गर्मी बनी रहे।",
               "Put on a warm layer so you stay warm.", "گَرٕم پَلَو لٲگِو یُتھ گَرمی روزِ۔"),
    "eyes": ("Har bees minute par door dekhein aur kam roshni mein screen na dekhein.",
             "हर बीस मिनट पर दूर देखें और कम रोशनी में स्क्रीन न देखें।",
             "Look far away every twenty minutes and avoid screens in poor light.",
             "پرٛٮ۪تھ وُہ مِنٹ پَتہٕ دوٗر وُچھِو۔ کَم گاشَس منٛز سکریٖن مہ وُچھِو۔"),
}
ADVICE = {routine: tuple(_END[i] + lines[i] for i in range(4)) for routine, lines in _NEXT.items()}

INDEX = {"hi": (0, 1), "en": (2, 2), "ks": (3, 3)}  # language: (shown, spoken)
