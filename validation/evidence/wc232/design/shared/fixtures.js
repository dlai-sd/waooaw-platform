/* Shared synthetic fixtures for specimens A, B and C. Everything here is invented (D14); nothing is a quote, score or measurement. */
window.FIX = {
  business: 'Lotus & Lace Bridal Studio',
  persona: { name: 'DiMaP', full: 'Digital Marketing Professional', initial: 'D' },
  tiles: [
    { id: 'business', name: 'Your business', why: 'So I can describe you accurately', q: 'What does the studio offer brides, and what makes it different?' },
    { id: 'customers', name: 'Your customers', why: 'So I speak to the right people', q: 'Who books you most, and who would you like more of?' },
    { id: 'brand', name: 'Your brand', why: 'So every post sounds like you', q: 'Which three words would you like clients to use about you?' },
    { id: 'services', name: 'Services and pricing', why: 'So I promote what earns', q: 'Which services are your most profitable?' },
    { id: 'bookings', name: 'Enquiries and bookings', why: 'So we measure what matters', q: 'How do enquiries reach you today, and how many become bookings?' },
    { id: 'goals', name: 'Your goals', why: 'So I know what success looks like', q: 'What should change in the next 90 days?' }
  ],
  jigStates: [
    ['attentive', '👁👂', 'Attentive', 'Tile chosen; DiMaP is listening for your answer'],
    ['processing', '🧠', 'Processing', 'Answer submitted; being reviewed. Not yet accepted'],
    ['enlight', '💡', 'Enlightenment', 'Accepted evidence produced a new insight'],
    ['fit', '🧩', 'Fit', 'Accepted tile settles into its slot'],
    ['celebrate', '🎉', 'Celebration', 'Reward, only after accepted evidence']
  ],
  profile: [
    ['Brand clarity', 3, 4, 'Two consistent posts, tone not yet written down'],
    ['Discoverability', 1, 2, 'Few searchable service pages'],
    ['Enquiry handling', 2, 3, 'Replies within a day, no tracking'],
    ['Measurement', 0, 1, 'No booking source recorded']
  ],
  // Illustrative packages: labels only, no real catalogue or price.
  pkg: { name: 'Growth (illustrative label)', price: 'Illustrative placeholder, not a quote. The authoritative GST-inclusive quote comes from billing.' },
  plan: [
    ['Mon', 'Bridal carousel', 'Instagram', 'Draft · plan-only', 'creative'],
    ['Tue', 'Search visibility observation', 'Website', 'Observation · read only', null],
    ['Wed', 'Customer story', 'Instagram', 'Schedule hint · not booked', null],
    ['Fri', 'Weekly performance review', 'Report', 'Scheduled review', 'results']
  ],
  creative: {
    v1: { head: 'Naturally you.', sub: 'Beautifully bridal.', caption: 'Your wedding day, your own kind of beautiful.', digest: '7f3a·01' },
    v2: { head: 'Naturally you, on your day.', sub: 'Weekday bridal trials now open.', caption: 'Book a calm weekday trial. Confidence without transformation.', digest: '7f3a·02' }
  },
  palette: ['#e9dfd1', '#b18b7e', '#b2b8a3', '#604c46'],
  lessons: [
    { id: 'L1', text: 'Clients respond to calm, personal language.', state: 'Applied', src: '3 replies, 14 Dec' },
    { id: 'L2', text: 'Weekend slots fill first; weekdays have spare capacity.', state: 'Recorded', src: 'Customer statement' },
    { id: 'L3', text: 'Avoid “transformation” wording.', state: 'Applied', src: 'Customer correction' }
  ],
  i18nNote: 'Interface strings only; unreviewed illustrative translations for en, hi, mr and ur. Other locales fall back to English in this specimen.',
  locales: ['en', 'hi', 'mr', 'ta', 'te', 'kn', 'gu', 'bn', 'ml', 'pa', 'ur'],
  i18n: {
    en: { today: 'Today', understanding: 'Understanding', profile: 'Profile', plan: 'Plan', creative: 'Creative', results: 'Results', learning: 'Learning', rights: 'Rights', whatsapp: 'WhatsApp', send: 'Send', ph: 'Ask, direct or collaborate with DiMaP…', hire: 'Hire DiMaP', free: 'Start free profiling', stop: 'Emergency stop', billing: 'Billing', data: 'My data', attach: 'Attach', mic: 'Microphone', home: 'My professionals', chat: 'Chat', work: 'Work', hub: 'Hub', more: 'More', prefs: 'Appearance and language' },
    hi: { today: 'आज', understanding: 'समझ', profile: 'प्रोफ़ाइल', plan: 'योजना', creative: 'क्रिएटिव', results: 'परिणाम', learning: 'सीख', rights: 'अधिकार', whatsapp: 'WhatsApp', send: 'भेजें', ph: 'DiMaP से पूछें, निर्देश दें या साथ मिलकर काम करें…', hire: 'DiMaP को नियुक्त करें', free: 'मुफ़्त प्रोफ़ाइलिंग शुरू करें', stop: 'आपातकालीन रोक', billing: 'बिलिंग', data: 'मेरा डेटा', attach: 'जोड़ें', mic: 'माइक्रोफ़ोन', home: 'मेरे प्रोफ़ेशनल', chat: 'चैट', work: 'काम', hub: 'हब', more: 'और', prefs: 'रूप और भाषा' },
    mr: { today: 'आज', understanding: 'समज', profile: 'प्रोफाइल', plan: 'योजना', creative: 'क्रिएटिव्ह', results: 'निकाल', learning: 'शिकणे', rights: 'हक्क', whatsapp: 'WhatsApp', send: 'पाठवा', ph: 'DiMaP ला विचारा, सूचना द्या किंवा एकत्र काम करा…', hire: 'DiMaP ची नेमणूक करा', free: 'मोफत प्रोफाइलिंग सुरू करा', stop: 'आपत्कालीन थांबवा', billing: 'बिलिंग', data: 'माझा डेटा', attach: 'जोडा', mic: 'मायक्रोफोन', home: 'माझे प्रोफेशनल', chat: 'चॅट', work: 'काम', hub: 'हब', more: 'अधिक', prefs: 'स्वरूप आणि भाषा' },
    ur: { today: 'آج', understanding: 'فہم', profile: 'پروفائل', plan: 'منصوبہ', creative: 'تخلیقی کام', results: 'نتائج', learning: 'سیکھنا', rights: 'حقوق', whatsapp: 'WhatsApp', send: 'بھیجیں', ph: 'DiMaP سے پوچھیں، ہدایت دیں یا مل کر کام کریں…', hire: 'DiMaP کو ملازم رکھیں', free: 'مفت پروفائلنگ شروع کریں', stop: 'ہنگامی روک', billing: 'بلنگ', data: 'میرا ڈیٹا', attach: 'منسلک کریں', mic: 'مائیکروفون', home: 'میرے پروفیشنل', chat: 'چیٹ', work: 'کام', hub: 'ہب', more: 'مزید', prefs: 'ظاہری شکل اور زبان' }
  }
};
