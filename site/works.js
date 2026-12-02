// Portfolio data. To add a work, add an object here (ask Claude: "הוסף עבודה").
// type: "web" or "video". tag: "עסק אמיתי" or "קונספט". Files live in assets/.
window.NUVO_WORKS = [
  { id: "perko-site", type: "web", title: "Perko", tag: "עסק אמיתי",
    descriptor: "פלטפורמת נאמנות לעסקים מקומיים. דף שמסביר, מדגים ומביא הצטרפויות.",
    image: "assets/img/perko-site-desktop.jpg", alt: "דף הנחיתה של Perko: כותרת, מסך אפליקציה ותמונת רקע",
    url: "https://getperko.com", linkLabel: "לצפייה בדף" },
  { id: "sir-site", type: "web", title: "חומר", tag: "קונספט",
    descriptor: "סדנת חרס של ערב אחד. הדף בנוי ככרטיס שנקרע לאורך קו אחד, ועובר לצ׳קאאוט.",
    image: "assets/img/sir-desktop.jpg", alt: "דף הנחיתה של חומר: כרטיס לערב סדנה",
    url: "works/sir/index.html", linkLabel: "לצפייה בדף" },
  { id: "foreman-site", type: "web", title: "Foreman", tag: "קונספט",
    descriptor: "סטארט-אפ AI באנגלית: סוכנים שעושים את העבודה. כהה וטכני, עם בקרות חיות בכותרת וחיבור לדמו.",
    image: "assets/img/foreman-desktop.jpg", alt: "דף הנחיתה של Foreman: כותרת ענקית ובקרות על רקע כהה",
    url: "works/foreman/index.html", linkLabel: "לצפייה בדף" },
  { id: "perko-video", type: "video", title: "Perko", tag: "עסק אמיתי",
    descriptor: "סרטון של 25 שניות: כל ההטבות במקום אחד, ורשת שכונתית אחת.",
    video: "assets/video/perko-promo.mp4", poster: "assets/img/perko-promo-poster.jpg" },
  { id: "sir-video", type: "video", title: "חומר", tag: "קונספט",
    descriptor: "סרטון טיפוגרפי של 14 שניות: גוש חימר שהופך לקערה.",
    video: "assets/video/sir-promo.mp4", poster: "assets/img/sir-video-poster.jpg" },
  { id: "foreman-video", type: "video", title: "Foreman", tag: "קונספט",
    descriptor: "סרטון של 15 שניות: משימה נכתבת, סוכנים עובדים, ואישור אחד שולח.",
    video: "assets/video/foreman-promo.mp4", poster: "assets/img/foreman-video-poster.jpg" }
];
