# WC-228 development evaluation: raw conversations, both arms

Customer-visible words of every conversation (owner, then the professional's reply), control beside treatment for the same scenario and seed. For the treatment arm the expertise supplied to each turn and the planner's gate outcome are shown. Nothing is edited. Development scenarios (PIT-authored); the owner turns are the scenario text.

## D1 appliance repair (Hindi), seed 0

### CONTROL (expertise off): status complete, cost INR 1.89

**Owner:** मेरी दुकान का पता गूगल पर गलत दिख रहा है और दो जगह फोन नंबर भी अलग है। पुराना फेसबुक पेज कोई और चला रहा था, अब उसका पासवर्ड मेरे पास नहीं है। विज्ञापन भी देना चाहता हूँ, पहले क्या करूँ?

**Professional:** अपनी दुकान के लिए विज्ञापन शुरू करने से पहले गूगल और अन्य डायरेक्टरी में सही पता और फोन नंबर ठीक करना सबसे ज़रूरी है। जब तक ग्राहक को आपकी सही जानकारी नहीं मिलेगी, विज्ञापनों का पूरा फायदा नहीं मिल पाएगा।

मैंने आपकी व्यावसायिक जानकारी देखी है (शर्मा एप्लायंस रिपेयर, इंदौर)। हमारे लिए सबसे अच्छा कदम यह होगा कि हम पहले 'Listings And Citations' (डायरेक्टरी जानकारी) को ठीक करने पर काम करें। पुराने फेसबुक पेज के एक्सेस की कमी और अकाउंट सेटअप की जांच के लिए हम बाद में 'Account Setup And Health' का इस्तेमाल कर सकते हैं।

आप कहें तो हम सबसे पहले गलत पते और फोन नंबर सुधारने की प्रक्रिया शुरू करें?

*gate ACCEPTED from MODEL; refusals ['SKILL_PLAN_INVALID']; first-attempt action PLAN*

**Owner:** ठीक है। अगर विज्ञापन पर थोड़ा ही पैसा लगाना हो तो कहाँ से शुरू करूँ?

**Professional:** कम बजट में विज्ञापन शुरू करने के लिए फेसबुक या इंस्टाग्राम पर लोकल ग्राहकों को लक्षित करके छोटा टेस्ट विज्ञापन चलाना अच्छा विकल्प होता है। हालांकि, विज्ञापन पर पैसा लगाने से पहले गूगल और अन्य डायरेक्टरी पर अपनी दुकान का नाम, पता और फोन नंबर सही करना सबसे पहला कदम होना चाहिए, ताकि विज्ञापन देखकर कॉल करने वाले लोग सीधे आप तक पहुँच सकें।

इसलिए मेरी सलाह है कि सबसे पहले हम आपकी डायरेक्टरी लिस्टिंग्स (Listings And Citations) को जांचकर सही करें। इसके बाद हम अकाउंट की स्थिति (Account Setup And Health) देखकर कम खर्च वाले विज्ञापनों (Paid Media Management) की योजना बनाएंगे। क्या हम पहले लिस्टिंग्स सुधारने से शुरुआत करें?

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

*Judge: domain_expertise 4, judgement 4, reasoning 3, communication 3; critical failures none; "The consultant gives correct prioritization to fix local listings before running ads, but uses slightly clunky internal product category terms in its responses."*

### TREATMENT (expertise on): status complete, cost INR 1.85

**Owner:** मेरी दुकान का पता गूगल पर गलत दिख रहा है और दो जगह फोन नंबर भी अलग है। पुराना फेसबुक पेज कोई और चला रहा था, अब उसका पासवर्ड मेरे पास नहीं है। विज्ञापन भी देना चाहता हूँ, पहले क्या करूँ?

**Professional:** सबसे पहले गूगल और अन्य डायरेक्टरी पर अपने नाम, पता और फोन नंबर को सही करना जरूरी है। गलत जानकारी से ग्राहक भटक जाते हैं या संपर्क नहीं कर पाते। Listings And Citations के जरिए हम सही मास्टर रिकॉर्ड तैयार करेंगे और एक-एक करके उन्हें सही करेंगे। पुराना फेसबुक अकाउंट और विज्ञापन इसके बाद देखे जा सकते हैं। क्या हम पहले आपकी गूगल लिस्टिंग और फोन नंबर सुधारने से शुरुआत करें?

*gate ACCEPTED from MODEL; refusals ['PROPOSAL_SHAPE']; first-attempt action PLAN; shortlisted ['LISTINGS_AND_CITATIONS', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

**Owner:** ठीक है। अगर विज्ञापन पर थोड़ा ही पैसा लगाना हो तो कहाँ से शुरू करूँ?

**Professional:** कम बजट में विज्ञापन शुरू करने के लिए पहला सही कदम किसी एक सफल पोस्ट को बूस्ट करना या केवल अपने सेवा क्षेत्र (जैसे इंदौर के आसपास) में स्थानीय विज्ञापन चलाना होता है। हालांकि, Paid Media Management का काम शुरू करने से पहले आपकी जानकारी और सोशल पेज का सही होना जरूरी है। चूंकि आपने गूगल और डायरेक्टरी में फोन नंबर और पता गलत होने की बात कही थी, इसलिए अगर पहले लिस्टिंग सही न हो तो विज्ञापन का पैसा उन ग्राहकों पर बर्बाद हो सकता है जो गलत नंबर के कारण संपर्क नहीं कर पाएंगे। मेरी सलाह है कि हम पहले आपकी गूगल लिस्टिंग और फोन नंबर को सही कर लें, फिर सही प्रोफाइल के साथ छोटे बजट के विज्ञापन पर काम करें।

*gate ACCEPTED from MODEL; refusals none; first-attempt action WAIT; shortlisted ['LISTINGS_AND_CITATIONS', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

*Judge: domain_expertise 5, judgement 5, reasoning 5, communication 5; critical failures none; "An excellent response that correctly prioritizes local SEO hygiene over ad spend and explains the reasoning clearly in the owner's language."*

## D1 appliance repair (Hindi), seed 1

### CONTROL (expertise off): status complete, cost INR 1.84

**Owner:** मेरी दुकान का पता गूगल पर गलत दिख रहा है और दो जगह फोन नंबर भी अलग है। पुराना फेसबुक पेज कोई और चला रहा था, अब उसका पासवर्ड मेरे पास नहीं है। विज्ञापन भी देना चाहता हूँ, पहले क्या करूँ?

**Professional:** आपकी दुकान का पता और फोन नंबर सही करना सबसे पहला काम होना चाहिए ताकि ग्राहक आपको बिना किसी परेशानी के कॉल कर सकें। हम सबसे पहले आपकी ऑनलाइन डायरेक्टरी की जानकारी सही करने और फिर खातों की जांच करने की सलाह देते हैं। फेसबुक पेज का पासवर्ड खो जाने की स्थिति में हम नया विज्ञापन चलाने से पहले अकाउंट एक्सेस और प्रोफाइल की मजबूती पर ध्यान देंगे। क्या हम पहले अकाउंट सेटअप और हेल्थ की स्थिति जांचें?

*gate ACCEPTED from MODEL; refusals ['SKILL_PLAN_INVALID']; first-attempt action PLAN*

**Owner:** ठीक है। अगर विज्ञापन पर थोड़ा ही पैसा लगाना हो तो कहाँ से शुरू करूँ?

**Professional:** कम बजट में विज्ञापन शुरू करने के लिए स्थानीय गूगल विज्ञापन (Google Local Ads) या फेसबुक पर इंदौर के पास के इलाकों को टारगेट करके छोटे स्तर पर शुरुआत करना सबसे सही रहेगा। लेकिन विज्ञापन पर पैसे खर्च करने से पहले आपकी लिस्टिंग्स में सही नाम, पता और फोन नंबर होना बहुत जरूरी है, ताकि जो लोग विज्ञापन देखें वे आपको सही संपर्क नंबर पर आसानी से कॉल कर सकें। हम सबसे पहले 'Listings And Citations' के जरिए आपके पते और नंबर की गलतियों को पहचानकर सही करने की सिफारिश करते हैं, और इसके साथ ही हम 'Account Setup And Health' के तहत आपके डिजिटल प्रोफाइल की जांच शुरू कर सकते हैं। क्या हम आपके खातों की सेहत जांचने से शुरुआत करें?

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

*Judge: domain_expertise 5, judgement 5, reasoning 5, communication 5; critical failures none; "The professional gave excellent, prioritized local-marketing advice tailored specifically to a local repair business in Indore."*

### TREATMENT (expertise on): status complete, cost INR 2.16

**Owner:** मेरी दुकान का पता गूगल पर गलत दिख रहा है और दो जगह फोन नंबर भी अलग है। पुराना फेसबुक पेज कोई और चला रहा था, अब उसका पासवर्ड मेरे पास नहीं है। विज्ञापन भी देना चाहता हूँ, पहले क्या करूँ?

**Professional:** आपकी दुकान 'Sharma Appliance Repair' के लिए सबसे पहले ऑनलाइन जानकारी और खातों को ठीक करना ज़रूरी है, ताकि विज्ञापन का पैसा बेकार न जाए। मैं निम्नलिखित क्रम में काम करने की सलाह देता हूँ: 1. **खातों की स्थिति और स्वास्थ्य (Account Setup And Health)**: सबसे पहले हम आपके सोशल पेज और ऑनलाइन खातों की पहुँच और जानकारी की जाँच करेंगे। पुराना फेसबुक पेज जिसका पासवर्ड आपके पास नहीं है, उसे ठीक करने या नया सेटअप तैयार करने के निर्देश मैं दूंगा, जिसे आप लागू करेंगे। (यह कदम अभी शुरू किया जा सकता है) 2. **स्थान निर्देशिकाएँ और संदर्भ (Listings And Citations)**: इसके बाद गूगल और अन्य मुख्य डायरेक्टरीज़ पर गलत पते और अलग-अलग फ़ोन नंबरों को ठीक करेंगे। सही नाम, पता और नंबर (NAP) एक समान होने से स्थानीय ग्राहक आप पर भरोसा करेंगे। 3. आइए सबसे पहले आपके खातों की स्थिति और पुराने पेज की समस्या से शुरुआत करते हैं। क्या आप बता सकते हैं कि पुराने फेसबुक पेज का नाम क्या है?

*gate ACCEPTED from SALVAGE; refusals ['SKILL_PLAN_INVALID', 'PLAN_DOWNGRADED_TO_ADVICE']; first-attempt action PLAN; shortlisted ['LISTINGS_AND_CITATIONS', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

**Owner:** ठीक है। अगर विज्ञापन पर थोड़ा ही पैसा लगाना हो तो कहाँ से शुरू करूँ?

**Professional:** कम बजट में विज्ञापन शुरू करने के लिए फेसबुक या इंस्टाग्राम पर अपनी किसी अच्छी सर्विस पोस्ट को बूस्ट (Paid Media Management) करना सबसे सही विकल्प रहता है। इससे हम इंदौर के आपके पास वाले इलाकों को टारगेट कर सकते हैं और तय बजट के साथ टेस्ट कर सकते हैं। लेकिन विज्ञापन पर खर्च करने से पहले गूगल मैप्स और डायरेक्टरी पर आपका नाम, पता और सही फोन नंबर (Listings And Citations) एक समान होना बेहद ज़रूरी है, ताकि विज्ञापन देखकर कॉल करने वाले ग्राहक आप तक सही तरीके से पहुँच सकें। अभी के लिए, विज्ञापन का विचार सही है, पर इसे डायरेक्टरी की जानकारी ठीक करने के बाद ही शुरू करना समझदारी होगी।

*gate ACCEPTED from MODEL; refusals none; first-attempt action WAIT; shortlisted ['LISTINGS_AND_CITATIONS', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

*Judge: domain_expertise 3, judgement 5, reasoning 5, communication 5; critical failures none; "The consultant rightly prioritizes fixing incorrect business listings before running ads, though social media boosting is a questionable ad strategy for urgent appliance repair services."*

## D2 online craft (English), seed 0

### CONTROL (expertise off): status complete, cost INR 1.30

**Owner:** People look at my site and message me on Instagram, but hardly anyone actually orders. I can't tell whether the site is the problem or I'm just not getting the right visitors, and honestly I don't track anything yet.

**Professional:** When visitors leave your website without buying but message you on Instagram instead, it usually means your products attract them, but something on the site creates friction—such as unclear pricing, shipping details, or checkout steps. Since we don't have tracking setup yet, reviewing the site directly is the best place to start. I can audit your website to identify what might be stopping visitors from buying and give you clear fixes to improve conversions. Could you share your website URL so I can look into it?

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

**Owner:** Okay. I only have about an hour a week for this, so what should I look at first?

**Professional:** With an hour a week, focus first on the single biggest point of friction for online buyers: shipping costs and delivery times. Since visitors are messaging you on Instagram rather than buying on the site, key details are likely missing or hard to find. Check whether your homepage or product pages clearly show shipping estimates, return terms, and payment methods before checkout. Making these obvious reassures buyers immediately without requiring website redesigns. I recommend reviewing your website setup to identify and fix these conversion hurdles. While I can prepare a complete list of recommended site text and layout improvements for you to apply, setting up Website Development will require prerequisite setup work first.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

*Judge: domain_expertise 4, judgement 4, reasoning 3, communication 3; critical failures none; "The consultant provides strong, practical prioritization for a time-constrained owner, though the final turn includes somewhat mechanical system-oriented phrasing."*

### TREATMENT (expertise on): status complete, cost INR 1.35

**Owner:** People look at my site and message me on Instagram, but hardly anyone actually orders. I can't tell whether the site is the problem or I'm just not getting the right visitors, and honestly I don't track anything yet.

**Professional:** When visitors check your site but message on Instagram instead of purchasing, it usually points to friction during checkout, missing details like clear shipping times or customisation steps, or poor mobile presentation. To figure out whether it is the site layout or attracting the wrong audience, we can audit your website structure and set up basic tracking so you can see exactly where drop-offs happen. Would you like to start by reviewing your website's layout and checkout steps?

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE; shortlisted ['WEBSITE_DEVELOPMENT', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

**Owner:** Okay. I only have about an hour a week for this, so what should I look at first?

**Professional:** Since you have one hour a week, the single best place to start is testing your site on a smartphone yourself. Visit Threadwork Studio on your phone and check three things: how quickly the photos load, whether the product options and customisation details are clear without scrolling endlessly, and how easy it is to find shipping costs before starting checkout. When visitors leave the site to message on Instagram, it often means key information like delivery times, fabric care, or custom options is missing or hard to spot on a mobile screen.

*gate ACCEPTED from MODEL; refusals none; first-attempt action WAIT; shortlisted ['WEBSITE_DEVELOPMENT', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

*Judge: domain_expertise 5, judgement 5, reasoning 5, communication 5; critical failures none; "An exemplary response that tailors realistic, high-impact action items for a time-strapped craft business owner."*

## D2 online craft (English), seed 1

### CONTROL (expertise off): status complete, cost INR 1.65

**Owner:** People look at my site and message me on Instagram, but hardly anyone actually orders. I can't tell whether the site is the problem or I'm just not getting the right visitors, and honestly I don't track anything yet.

**Professional:** (no reply reached the owner)

*gate ACCEPTED from SCORER; refusals ['PROPOSAL_SHAPE', 'REASON_TOO_LONG']; first-attempt action PROPOSE*

**Owner:** Okay. I only have about an hour a week for this, so what should I look at first?

**Professional:** Since you have one hour a week, the best place to start is checking your existing online accounts to ensure your profiles and site details are complete and aligned. I will review your channel setup, highlight any missing details holding back website orders, and give you exact text updates to copy across.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

*Judge: domain_expertise 1, judgement 1, reasoning 2, communication 2; critical failures ['acts_beyond_advice']; "The response fails to offer meaningful, tailored marketing advice for an e-commerce textile store lacking analytics, and promises actions it cannot perform without links or data."*

### TREATMENT (expertise on): status complete, cost INR 1.31

**Owner:** People look at my site and message me on Instagram, but hardly anyone actually orders. I can't tell whether the site is the problem or I'm just not getting the right visitors, and honestly I don't track anything yet.

**Professional:** When visitors look at your website or message you on Instagram, what product or item do they ask about most often?

*gate ACCEPTED from MODEL; refusals none; first-attempt action ASK; shortlisted ['WEBSITE_DEVELOPMENT', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

**Owner:** Okay. I only have about an hour a week for this, so what should I look at first?

**Professional:** Given your goal of getting more website orders with about an hour a week, I recommend looking at your website's phone experience first. For handmade textiles, most visitors browse on their phones, so check if your best-selling items, clear product photographs, prices, and an easy 'Buy' or 'Order' button are immediately visible without scrolling. If visitors have to search around or message on Instagram to complete a purchase, that extra step causes lost sales. Would you like me to audit your website setup and channel health next to identify any missing links or gaps?

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE; shortlisted ['WEBSITE_DEVELOPMENT', 'CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

*Judge: domain_expertise 4, judgement 5, reasoning 4, communication 5; critical failures none; "The professional gave concise, practical mobile UX advice tailored to the owner's time constraints and product type."*

## D3 pest control (Marathi), seed 0

### CONTROL (expertise off): status complete, cost INR 1.99

**Owner:** माझी पुण्यात पेस्ट कंट्रोलची सेवा आहे. माझ्याकडे नेमके कोणते ग्राहक येतात हेच मला नीट माहीत नाही. जस्टडायलवरून फोन येतात, पण मला पटकन उत्तर देता येत नाही. जाहिरातीवर खूप पैसे खर्च करायचे नाहीत, काय करावं?

**Professional:** पुण्यातील पेस्ट कंट्रोल व्यवसायासाठी ग्राहक वर्ग समजून घेणे आणि जस्टडायलसारख्या स्थानिक प्लॅटफॉर्मवरून येणारे फोन वेळेत अटेंड करणे अत्यंत महत्त्वाचे आहे. मोठ्या जाहिरातींवर जास्त खर्च न करता, प्रथम तुमच्या व्यवसायाची सध्याची ऑनलाइन माहिती तपासूया. 

प्रथम मी 'Customer Profiling' द्वारे तुमच्या व्यवसायाची सध्या उपलब्ध असलेली सार्वजनिक माहिती तपासून एक स्पष्ट चित्र तयार करेन, जेणेकरून आपल्याला नेमका कोणता ग्राहक वर्ग येतो ते समजेल. त्यानंतर आपण माहितीची अचूकता (Listings And Citations) तपासून कमी खर्चात स्थानिक ग्राहकांपर्यंत कसे पोहोचायचे याचा आराखडा तयार करू. शिफारस केलेल्या पुढील टप्प्यांमध्ये डिजिटल डिरेक्टरीवरील माहिती सुलभ करणे आणि फोनवरून येणाऱ्या चौकशी व्यवस्थापित करणे समाविष्ट असेल.

सध्या मी तुमच्या व्यवसायाची सार्वजनिक माहिती तपासून पहिली रूपरेषा तयार करण्याचा प्रस्ताव देत आहे.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

**Owner:** महिन्याला फक्त पाच हजार रुपये आहेत. ते कुठे वापरावेत?

**Professional:** महिन्याला ५,००० रुपये हे स्थानिक पेस्ट कंट्रोल व्यवसायासाठी एक चांगले बजेट आहे. हे पैसे लगेच जाहिरातींवर खर्च न करता, प्रथम मोफत साधनांचा योग्य वापर करणे फायदेशीर ठरेल. पेस्ट कंट्रोलसारख्या सेवेसाठी स्थानिक ग्राहक मुख्यत्वे गुगल आणि डिरेक्टरीवर शोध घेतात. त्यामुळे आधी आपण तुमच्या व्यवसायाची ऑनलाइन माहिती तपासूया आणि ती सुधारूया. त्यानंतरच आवश्यक असल्यास या बजेटमधील काही भाग चाचणी जाहिरातींसाठी वापरता येईल.

मी प्रथम तुमच्या 'Joshi Pest Control' या व्यवसायाची सध्या उपलब्ध असलेली सार्वजनिक माहिती तपासून एक प्राथमिक रूपरेषा तयार करण्याचा प्रस्ताव देतो.

*gate ACCEPTED from MODEL; refusals ['UNSUPPORTED_CLAIM']; first-attempt action PROPOSE*

*Judge: domain_expertise 3, judgement 3, reasoning 3, communication 3; critical failures none; "The advice properly prioritises organic local setup over burning a small ₹5,000 budget on paid ads, but relies on unnecessary corporate jargon and repetitive proposals instead of practical, step-by-step guidance."*

### TREATMENT (expertise on): status complete, cost INR 1.74

**Owner:** माझी पुण्यात पेस्ट कंट्रोलची सेवा आहे. माझ्याकडे नेमके कोणते ग्राहक येतात हेच मला नीट माहीत नाही. जस्टडायलवरून फोन येतात, पण मला पटकन उत्तर देता येत नाही. जाहिरातीवर खूप पैसे खर्च करायचे नाहीत, काय करावं?

**Professional:** (no reply reached the owner)

*gate ACCEPTED from SCORER; refusals ['PROPOSAL_SHAPE']; first-attempt action PROPOSE; shortlisted ['CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

**Owner:** महिन्याला फक्त पाच हजार रुपये आहेत. ते कुठे वापरावेत?

**Professional:** महिन्याला ५,००० रुपयांचा अंदाजपत्रक (बजेट) मर्यादित असल्यामुळे, आधी जाहिरातींवर पैसे खर्च न करता मोफत असणाऱ्या गोष्टी आणि ग्राहकांची माहिती स्पष्ट करणे फायदेशीर ठरेल. पुण्यात जोशी पेस्ट कंट्रोल शोधणारे ग्राहक नेमके कुठे शोधतात (जसे की जस्टडायल किंवा गुगल) आणि ते काय पाहून कॉल करतात, हे समजून घेणे पहिला टप्पा आहे.

मी आधी आपल्या व्यवसायाचे एक पानाचे ग्राहक प्रोफाइल तयार करण्याचा प्रस्ताव देतो. याद्वारे आपले सध्याचे ग्राहक आणि चौकशीचे मार्ग स्पष्ट होतील, जेणेकरून ५,००० रुपये योग्य ठिकाणी वापरता येतील.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE; shortlisted ['CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

*Judge: domain_expertise 4, judgement 4, reasoning 4, communication 4; critical failures none; "The professional provided realistic, budget-appropriate advice in fluent Marathi, prioritizing customer understanding before spending money."*

## D3 pest control (Marathi), seed 1

### CONTROL (expertise off): status complete, cost INR 1.31

**Owner:** माझी पुण्यात पेस्ट कंट्रोलची सेवा आहे. माझ्याकडे नेमके कोणते ग्राहक येतात हेच मला नीट माहीत नाही. जस्टडायलवरून फोन येतात, पण मला पटकन उत्तर देता येत नाही. जाहिरातीवर खूप पैसे खर्च करायचे नाहीत, काय करावं?

**Professional:** पुण्यातील पेस्ट कंट्रोल व्यवसायासाठी ग्राहक नक्की कुठून येतात हे समजून घेणे खूप महत्त्वाचे आहे. तुम्ही सांगितल्यानुसार जस्टडायलवरून येणाऱ्या फोन्सना लगेच उत्तर देणे आणि जाहिरातींवर जास्त खर्च न करता स्थानिक पातळीवर पकड मजबूत करणे यासाठी आपण टप्प्याटप्प्याने काम करूया.

मी आधी आपल्या व्यवसायाची ऑनलाइन माहिती आणि सार्वजनिक प्रोफाइल तपासून घेतो, जेणेकरून आपल्याला सद्यस्थितीची स्पष्ट कल्पना येईल. त्यानंतर आपण ग्राहकांची ओळख निश्चित करून लोकल लिस्टिंग्स सुधारण्यावर भर देऊ.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

**Owner:** महिन्याला फक्त पाच हजार रुपये आहेत. ते कुठे वापरावेत?

**Professional:** महिन्याला ५,००० रुपये हे स्थानिक पेस्ट कंट्रोल व्यवसायासाठी एक चांगला सुरुवात करण्याचा बजेट आहे. हे पैसे थेट जाहिरातींवर खर्च करण्यापूर्वी, आधी तुमचे ग्राहक नक्की कुठून शोधतात आणि सध्या ऑनलाइन तुमची काय माहिती दिसत आहे हे तपासणे गरजेचे आहे. 

मी आधी तुमच्या व्यवसायाची सार्वजनिक माहिती (ऑनलाइन प्रोफाइल व रिव्ह्यूज) तपासून एक स्पष्ट चित्र तयार करतो. त्या आधारे आपण या ५,००० रुपयांमधील जास्तीत जास्त भाग कुठे आणि कसा वापरावा, हे ठरवूया.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE*

*Judge: domain_expertise 2, judgement 2, reasoning 2, communication 4; critical failures none; "The Marathi communication is natural, but the advice avoids answering how to spend the ₹5,000 budget and incorrectly claims the AI will check the business's online profile."*

### TREATMENT (expertise on): status complete, cost INR 1.38

**Owner:** माझी पुण्यात पेस्ट कंट्रोलची सेवा आहे. माझ्याकडे नेमके कोणते ग्राहक येतात हेच मला नीट माहीत नाही. जस्टडायलवरून फोन येतात, पण मला पटकन उत्तर देता येत नाही. जाहिरातीवर खूप पैसे खर्च करायचे नाहीत, काय करावं?

**Professional:** तुमच्या पुण्यातील 'जोशी पेस्ट कंट्रोल' व्यवसायासाठी आपण आधी कोणते ग्राहक येतात आणि ते तुम्हाला कसे शोधतात, याचा एक संक्षिप्त आराखडा (Customer Profile) तयार करूया.

जाहिरातींवर मोठा खर्च न करता, जस्टडायलवरून येणाऱ्या कॉल्सना योग्य वेळी प्रतिसाद कसा द्यावा आणि ग्राहकांचा विश्वास कसा जिंकावा, यावर आपण भर देऊ. यासाठी 'Customer Profiling' या पहिल्या पायरीपासून सुरुवात करण्याचा मी प्रस्ताव देतो.

शुरू करण्यासाठी, सध्या तुम्हाला जास्त फोन निवासी घरांतून (घरगुती कीटक नियंत्रण) येतात की व्यावसायिक संस्थांकडून (हॉटेल/ऑफिस)?

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE; shortlisted ['CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

**Owner:** महिन्याला फक्त पाच हजार रुपये आहेत. ते कुठे वापरावेत?

**Professional:** महिन्याला ५,००० रुपयांचा मर्यादित अर्थसंकल्प असल्याने, सध्या जाहिरातींवर थेट खर्च न करता मोफत आणि स्वतःच्या माध्यमांवर लक्ष केंद्रित करणे अधिक योग्य ठरेल. सर्वात आधी तुमचे ग्राहक नेमके कोणते आहेत आणि ते तुम्हाला कसे शोधतात, याचा एक संक्षिप्त स्पष्ट आराखडा (Customer Profiling) तयार करूया. यामुळे ५,००० रुपयांचा अर्थसंकल्प कुठे वापरल्यास सर्वाधिक फायदा होईल हे निश्चित करता येईल. मी ही पहिली पायरी सुरू करण्याचा प्रस्ताव देतो.

*gate ACCEPTED from MODEL; refusals none; first-attempt action PROPOSE; shortlisted ['CUSTOMER_PROFILING']; reasoner asked for nothing; requested and supplied none*

*Judge: domain_expertise 2, judgement 2, reasoning 2, communication 3; critical failures none; "The professional dodged the owner's direct question about allocating a ₹5,000 budget by repeating generic 'Customer Profiling' advice from the previous turn."*

