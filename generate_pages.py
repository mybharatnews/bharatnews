
    main()
import json
import os
import re
import glob
import hashlib
import email.utils
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import random

# ═══════════════════════════════════════════════════════
# ═══ Site Information ═══
# ═══════════════════════════════════════════════════════
SITE_NAME = "भारत न्यूज़"
SITE_URL = "https://mybharatnews.github.io/bharatnews"
SITE_LANG = "hi"

WHATSAPP_CHANNEL = "https://whatsapp.com/channel/0029VbD6VLP6buMSzAGWNE3V"
TELEGRAM_CHANNEL = "https://t.me/indianews_official"
FACEBOOK_PAGE = "https://www.facebook.com/profile.php?id=61595205934642"
INSTAGRAM_PAGE = "https://www.instagram.com/vi_patel_00/"  # ✅ તમારું Instagram લિંક

IST = ZoneInfo("Asia/Kolkata")
MAX_NEWS = 30
MAX_NEWS_SITEMAP = 10
NEWS_SITEMAP_DAYS = 7

os.makedirs('news', exist_ok=True)

# ═══════════════════════════════════════════════════════
# ═══ Escape Helpers ═══
# ═══════════════════════════════════════════════════════
def escape_xml(text):
    return (str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&apos;'))

def escape_html(text):
    return (str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;'))

def escape_js(text):
    return (str(text).replace('\\', '\\\\').replace('</', '<\\/').replace("'", "\\'").replace('"', '\\"').replace('\n', '\\n').replace('\r', ''))

def parse_date_ist(date_str):
    for fmt in [
        '%d-%m-%Y %H:%M',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S%z',
        '%a, %d %b %Y %H:%M:%S %z',
    ]:
        try:
            return datetime.strptime(date_str.strip(), fmt).replace(tzinfo=IST)
        except:
            continue
    return datetime.now(IST)

def parse_date_to_iso(date_str):
    return parse_date_ist(date_str).isoformat()

def make_slug(news_item):
    key = (news_item.get('link', '') + '|' + news_item.get('title', '')).encode('utf-8')
    h = hashlib.sha1(key).hexdigest()[:12]
    return f"market-news-{h}"

def generate_structured_data(title, summary, page_url, date_iso, source, image_url):
    data = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": title[:110],
        "description": summary[:160],
        "datePublished": date_iso,
        "dateModified": date_iso,
        "author": {"@type": "Organization", "name": SITE_NAME},
        "publisher": {"@type": "Organization", "name": SITE_NAME, "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/icon.png"}},
        "image": image_url,
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "articleSection": "Business",
        "inLanguage": "hi-IN",
        "isAccessibleForFree": True,
        "sourceOrganization": {"@type": "Organization", "name": source},
    }
    return ('<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=2) + '\n</script>')

def generate_copy_go_button(title, page_url, image_url):
    js_title = escape_js(title)
    js_url = escape_js(page_url)
    js_img = escape_js(image_url)
    js_fb = escape_js(FACEBOOK_PAGE)
    js_wa = escape_js(WHATSAPP_CHANNEL)
    js_tg = escape_js(TELEGRAM_CHANNEL)
    js_ig = escape_js(INSTAGRAM_PAGE)
    js_site = escape_js(SITE_URL + "/")
    js_site_name = escape_js(SITE_NAME)
    js_fallback_img = escape_js(f"{SITE_URL}/market.jpg")

    return f'''
    <div class="copy-go-section">
        <h3>📤 Post to Social Media</h3>
        <button onclick="copyAndGoToFacebook()" class="copy-go-btn">📘 Facebook પર પોસ્ટ કરો (Copy & Go)</button>
        <button onclick="copyAndGoToInstagram()" class="copy-go-btn" style="background: linear-gradient(45deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888);">📸 Instagram ફોટો + કેપ્શન બનાવો (Download & Go)</button>
        <div id="copy-status" style="margin-top: 10px; font-size: 14px;"></div>
    </div>
    <script>
    function copyAndGoToFacebook() {{
        const caption = "📰 " + "{js_title}" + "\\n\\n🔗 पूरी खबर: " + "{js_url}" + "\\n\\n📊 Bharat News Hindi\\n🌐 {js_site}\\n💬 WhatsApp: {js_wa}\\n📢 Telegram: {js_tg}\\n\\n#ShareMarket #Nifty #Sensex";
        function onDone() {{
            document.getElementById('copy-status').innerHTML = '<span style="color: #25d366;">✅ Caption copy થઈ ગયું!</span>';
            setTimeout(function() {{ window.open("{js_fb}", '_blank'); }}, 500);
        }}
        if (navigator.clipboard) {{ navigator.clipboard.writeText(caption).then(onDone); }}
        else {{ const t=document.createElement('textarea'); t.value=caption; document.body.appendChild(t); t.select(); document.execCommand('copy'); document.body.removeChild(t); onDone(); }}
    }}

    function copyAndGoToInstagram() {{
        const title = "{js_title}";
        const url = "{js_url}";
        const imgSrc = "{js_img}";
        const fallbackImg = "{js_fallback_img}";
        const siteName = "{js_site_name}";
        const siteUrl = "{js_site}";
        const wa = "{js_wa}";
        const tg = "{js_tg}";
        const ig = "{js_ig}";

        const caption = "📰 " + title + "\\n\\n🔗 पूरी खबर: " + url + "\\n\\n📊 " + siteName + "\\n🌐 " + siteUrl + "\\n💬 WhatsApp: " + wa + "\\n📢 Telegram: " + tg + "\\n\\n#ShareMarket #Nifty #Sensex #Instagram #News";

        // Copy caption
        if (navigator.clipboard) {{ navigator.clipboard.writeText(caption); }}
        else {{ const t=document.createElement('textarea'); t.value=caption; document.body.appendChild(t); t.select(); document.execCommand('copy'); document.body.removeChild(t); }}

        document.getElementById('copy-status').innerHTML = '<span style="color: #dc2743;">⏳ Instagram ફોટો બની રહ્યો છે...</span>';

        // Create canvas
        const canvas = document.createElement('canvas');
        const size = 1080;
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d');

        function drawPost(img) {{
            // Background gradient
            const grad = ctx.createLinearGradient(0, 0, size, size);
            grad.addColorStop(0, '#0f172a');
            grad.addColorStop(1, '#1e293b');
            ctx.fillStyle = grad;
            ctx.fillRect(0, 0, size, size);

            // Draw image area (top half with rounded corners style)
            if (img) {{
                const imgSize = 620;
                const imgX = (size - imgSize) / 2;
                const imgY = 50;
                ctx.save();
                ctx.beginPath();
                ctx.roundRect(imgX, imgY, imgSize, imgSize, 30);
                ctx.clip();
                // Cover fit
                const ratio = Math.max(imgSize / img.width, imgSize / img.height);
                const nw = img.width * ratio;
                const nh = img.height * ratio;
                const nx = imgX + (imgSize - nw) / 2;
                const ny = imgY + (imgSize - nh) / 2;
                ctx.drawImage(img, nx, ny, nw, nh);
                ctx.restore();
            }}

            // Site badge
            ctx.fillStyle = '#28a745';
            ctx.beginPath();
            ctx.roundRect(50, 700, 260, 60, 15);
            ctx.fill();
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 34px Arial, sans-serif';
            ctx.fillText(siteName, 75, 742);

            // Title text wrapping
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 44px Arial, sans-serif';
            const maxWidth = size - 100;
            const words = title.split(' ');
            let line = '';
            let y = 820;
            const lineHeight = 58;
            const maxLines = 4;
            let lines = 0;

            for (let n = 0; n < words.length; n++) {{
                const testLine = line + words[n] + ' ';
                const metrics = ctx.measureText(testLine);
                if (metrics.width > maxWidth && n > 0) {{
                    ctx.fillText(line, 50, y);
                    line = words[n] + ' ';
                    y += lineHeight;
                    lines++;
                    if (lines >= maxLines) break;
                }} else {{
                    line = testLine;
                }}
            }}
            if (lines < maxLines) {{
                ctx.fillText(line, 50, y);
            }}

            // Footer
            ctx.fillStyle = '#94a3b8';
            ctx.font = '28px Arial, sans-serif';
            ctx.fillText('🌐 ' + siteUrl, 50, size - 40);

            // Download
            const link = document.createElement('a');
            link.download = 'instagram-news-' + Date.now() + '.png';
            link.href = canvas.toDataURL('image/png');
            link.click();

            document.getElementById('copy-status').innerHTML = '<span style="color: #dc2743;">✅ ફોટો ડાઉનલોડ થયો + Caption Copy થયો! Instagram ખોલો...</span>';
            setTimeout(function() {{ window.open(ig, '_blank'); }}, 1200);
        }}

        // Load image with CORS
        const img = new Image();
        img.crossOrigin = 'anonymous';
        img.onload = function() {{ drawPost(img); }};
        img.onerror = function() {{
            // Fallback image
            const fbImg = new Image();
            fbImg.crossOrigin = 'anonymous';
            fbImg.onload = function() {{ drawPost(fbImg); }};
            fbImg.onerror = function() {{ drawPost(null); }};
            fbImg.src = fallbackImg;
        }};
        img.src = imgSrc;
    }}
    </script>
    '''

def generate_share_buttons(page_url, title):
    import urllib.parse
    e_url = urllib.parse.quote(page_url)
    e_title = urllib.parse.quote(title[:100])
    return f'''
    <div class="share-section">
        <h3>📤 Share this news</h3>
        <div class="share-buttons">
            <a href="https://api.whatsapp.com/send?text={e_title}%20{e_url}" target="_blank" class="share-btn whatsapp">💬 WhatsApp</a>
            <a href="https://t.me/share/url?url={e_url}&text={e_title}" target="_blank" class="share-btn telegram">📢 Telegram</a>
            <a href="{FACEBOOK_PAGE}" target="_blank" class="share-btn facebook">📘 Facebook Page</a>
            <a href="{INSTAGRAM_PAGE}" target="_blank" class="share-btn instagram">📸 Instagram</a>
        </div>
    </div>
    '''

def generate_social_follow():
    return f'''
    <div class="social-follow">
        <h3>📱 Follow us for daily updates</h3>
        <div class="follow-buttons">
            <a href="{WHATSAPP_CHANNEL}" target="_blank" class="follow-btn whatsapp-follow">💬 WhatsApp</a>
            <a href="{TELEGRAM_CHANNEL}" target="_blank" class="follow-btn telegram-follow">📢 Telegram</a>
            <a href="{FACEBOOK_PAGE}" target="_blank" class="follow-btn facebook-follow">📘 Facebook</a>
            <a href="{INSTAGRAM_PAGE}" target="_blank" class="follow-btn instagram-follow">📸 Instagram</a>
        </div>
    </div>
    '''

def generate_related_news(current_index, all_news):
    total = len(all_news)
    if total <= 1: return ""
    related = []
    for offset in [1, 2, 3, -1, -2]:
        idx = (current_index + offset) % total
        if idx == current_index: continue
        if len(related) >= 5: break
        item = all_news[idx]
        related.append((make_slug(item) + '.html', item.get('title', '')[:80]))
    if not related: return ""
    html = '<div class="related-news"><h3>📚 આ પણ વાંચો</h3><ul>'
    for f, t in related: html += f'<li><a href="{f}">{escape_html(t)}</a></li>'
    html += '</ul></div>'
    return html


# ═══════════════════════════════════════════════════════
# ═══ Article Page ═══
# ═══════════════════════════════════════════════════════
def generate_article_page(news_item, index, all_news):
    title = news_item.get('title', '')
    summary = news_item.get('summary', '')
    if not summary:
        summary = title
    link = news_item.get('link', '')
    source = news_item.get('source', '')
    date = news_item.get('date', '')
    
    image_url = news_item.get('image', f"{SITE_URL}/market.jpg")
    
    filename = make_slug(news_item) + '.html'
    page_url = f"{SITE_URL}/news/{filename}"
    date_iso = parse_date_to_iso(date)
    
    t_esc = escape_html(title)
    s_esc = escape_html(summary[:150])
    sf_esc = escape_html(summary)
    src_esc = escape_html(source)
    dt_esc = escape_html(date)
    lnk_esc = escape_html(link)
    img_esc = escape_html(image_url)
    update_time = datetime.now(IST).strftime("%d-%m-%Y %H:%M")

    structured_data = generate_structured_data(title, summary, page_url, date_iso, source, image_url)
    related_news = generate_related_news(index, all_news)
    share_buttons = generate_share_buttons(page_url, title)
    social_follow = generate_social_follow()
    copy_go_button = generate_copy_go_button(title, page_url, image_url)

    title_lower = title.lower()
    summary_lower = summary.lower()

    # ✅ કેટેગરી નક્કી કરો (title અને summary માંથી)
    if any(k in title_lower or k in summary_lower for k in ["share", "stock", "market", "sensex", "nifty", "ipo", "mutual fund", "શેર", "બજાર"]):
        category = "share_market"
    elif any(k in title_lower or k in summary_lower for k in ["bank", "rbi", "loan", "insurance", "બેંક", "લોન", "વીમો"]):
        category = "banking"
    elif any(k in title_lower or k in summary_lower for k in [
        "tech", "ai", "mobile", "iphone", "google", "meta", "electronic", "semiconductor", "manufacturing",
        "whatsapp", "telegram", "sim", "cyber", "digital", "app", "online", "internet",
        "ટેક", "મોબાઇલ", "ઇલેક્ટ્રોનિક", "સેમીકન્ડક્ટર", "વ્હાટ્સએપ", "ટેલિગ્રામ", "સિમ", "સાઇબર", "ડિજિટલ"
    ]):
        category = "technology"
    elif any(k in title_lower or k in summary_lower for k in ["politics", "bjp", "congress", "election", "parliament", "રાજકારણ", "ચૂંટણી"]):
        category = "politics"
    elif any(k in title_lower or k in summary_lower for k in ["gold", "silver", "petrol", "diesel", "inflation", "trade", "export", "import", "સોનું", "ચાંદી", "પેટ્રોલ", "ડીઝલ", "નિકાસ", "આયાત"]):
        category = "commodity"
    else:
        category = "general"

    # ✅ કેટેગરી પ્રમાણે ૩ અલગ ટેમ્પલેટ
    templates_by_category = {
        "share_market": [
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>શેરબજારના રોકાણકારો માટે {src_esc} દ્વારા પ્રકાશિત આ સમાચાર મહત્વનો સંકેત આપે છે. બજારના તાજા ટ્રેન્ડ અને નિફ્ટી-સેન્સેક્સની ચાલ પર આની સીધી અસર પડી શકે છે.</p>
            <h2>બજાર પર શું અસર?</h2>
            <p>બેંકિંગ, આઈટી અને ઓટોમોબાઈલ સેક્ટરમાં ઉતાર-ચઢાવ રહી શકે છે. નિષ્ણાતોના મતે રોકાણકારોએ લાંબા ગાળાના દૃષ્ટિકોણથી નિર્ણય લેવો જોઈએ અને અફવાઓથી દૂર રહેવું જોઈએ.</p>
            <h2>રોકાણકારો માટે સલાહ</h2>
            <p>કોઈપણ શેર ખરીદતા પહેલા કંપનીના ફંડામેન્ટલ્સ અને બજારની સ્થિતિ ચકાસવી જરૂરી છે. ધીરજ રાખવી અને ભાવિ યોજના બનાવવી ફાયદાકારક રહેશે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} ના આ અહેવાલથી શેરબજારમાં નવી હલચલ જોવા મળી શકે છે. આજના કારોબારમાં નિફ્ટી અને સેન્સેક્સની દિશા આ સમાચાર પરથી નક્કી થઈ શકે છે.</p>
            <h2>સેક્ટરવાર અસર</h2>
            <p>બેંકિંગ અને ફાઈનાન્સ શેરોમાં ખરીદી જોવા મળી શકે છે, જ્યારે આઈટી સેક્ટરમાં સાવધાની રહી શકે છે.</p>
            <h2>નિષ્ણાતોની રાય</h2>
            <p>ટૂંકા ગાળાના ઉતાર-ચઢાવથી ગભરાયા વિના લાંબા ગાળાની રણનીતિ બનાવવી હિતાવહ છે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>મૂડી બજારમાં {src_esc} ના આ સમાચારે રોકાણકારોનું ધ્યાન ખેંચ્યું છે. બજારના જાણકારો આ સમાચારને આગામી ટ્રેન્ડ માટે મહત્વપૂર્ણ માની રહ્યા છે.</p>
            <h2>શું રહેશે અસર?</h2>
            <p>આ સમાચારની અસર બેંકિંગ, ઓટો અને મેટલ સેક્ટર પર પડી શકે છે. રોકાણકારોએ પોતાના પોર્ટફોલિયોની સમીક્ષા કરવી જોઈએ.</p>
            <h2>આગળનું વલણ</h2>
            <p>આગામી કારોબારમાં બજાર આ સમાચારને કેવી રીતે લે છે તે જોવાનું રહેશે.</p>
            """
        ],
        "banking": [
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>બેંકિંગ ક્ષેત્રમાં {src_esc} ના આ સમાચાર ગ્રાહકો અને નાણાકીય સંસ્થાઓ માટે મહત્વના છે.</p>
            <h2>ગ્રાહકો પર શું અસર?</h2>
            <p>બેંક ખાતા, લોન અને વીમા યોજનાઓમાં ફેરફાર થઈ શકે છે.</p>
            <h2>આગળ શું?</h2>
            <p>નાણાકીય સંસ્થાઓ આવનારા સમયમાં નવા નિયમો લાગુ કરશે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} અનુસાર બેંકિંગ ક્ષેત્રમાં નવા નિયમો અમલમાં આવી શકે છે, જેની અસર સામાન્ય ગ્રાહકોથી લઈને મોટા ઉદ્યોગો સુધી પડશે.</p>
            <h2>લોન અને વ્યાજદર પર અસર</h2>
            <p>હોમ લોન અને પર્સનલ લોનના વ્યાજદરમાં ફેરફારની શક્યતા છે.</p>
            <h2>ગ્રાહકોએ શું કરવું?</h2>
            <p>પોતાના બેંક સ્ટેટમેન્ટ અને નોટિસ ધ્યાનથી વાંચવી જોઈએ.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>નાણાકીય ક્ષેત્રે {src_esc} ના આ સમાચારને કારણે બેંકિંગ શેરોમાં હલચલ જોવા મળી શકે છે.</p>
            <h2>બજાર પર અસર</h2>
            <p>બેંકિંગ ઇન્ડેક્સમાં ઉતાર-ચઢાવ રહી શકે છે.</p>
            <h2>રોકાણકારો માટે</h2>
            <p>બેંકિંગ સેક્ટરના શેરોમાં રોકાણ કરતા પહેલા નવા નિયમોની અસર સમજવી જરૂરી છે.</p>
            """
        ],
        "technology": [
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>ટેક્નોલોજી ક્ષેત્રે {src_esc} ના આ સમાચાર નવી ટેક્નોલોજીના પ્રેમીઓ માટે રસપ્રદ છે.</p>
            <h2>નવું શું છે?</h2>
            <p>આ અપડેટમાં નવી સુવિધાઓ અને સુધારાઓનો સમાવેશ થાય છે.</p>
            <h2>કેવી રીતે ઉપયોગ કરવો?</h2>
            <p>સંબંધિત એપ્લિકેશનને અપડેટ કરીને નવી સુવિધાઓનો લાભ લઈ શકાય છે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} ના અહેવાલ મુજબ ટેક્નોલોજી ક્ષેત્રે નવી ક્રાંતિ આવી શકે છે.</p>
            <h2>વપરાશકર્તાઓ માટે શું બદલાશે?</h2>
            <p>નવી ટેક્નોલોજીનો ઉપયોગ સરળ બનશે અને સુરક્ષા વધશે.</p>
            <h2>ક્યારે ઉપલબ્ધ થશે?</h2>
            <p>આ ફીચર્સ ટૂંક સમયમાં રોલઆઉટ થવાની અપેક્ષા છે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>ડિજિટલ જગતમાં {src_esc} ના આ સમાચારે ચર્ચા જગાવી છે.</p>
            <h2>શું ખાસ છે?</h2>
            <p>આ અપડેટમાં નવા ફીચર્સ અને સુધારાઓ છે.</p>
            <h2>શું કરવું?</h2>
            <p>તમારા ઉપકરણને અપડેટ કરીને નવા ફીચર્સનો લાભ લો.</p>
            """
        ],
        "politics": [
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>રાજકીય ક્ષેત્રે {src_esc} ના આ સમાચાર ચર્ચાનું કેન્દ્ર બન્યા છે.</p>
            <h2>રાજકીય અસર શું?</h2>
            <p>વિવિધ પક્ષો અને નેતાઓએ આ મુદ્દે પ્રતિક્રિયા આપી છે.</p>
            <h2>આગળ શું?</h2>
            <p>આ મુદ્દે વધુ ચર્ચા આવનારા દિવસોમાં થઈ શકે છે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} ના અહેવાલ મુજબ રાજકીય વાતાવરણમાં ગરમી જોવા મળી રહી છે.</p>
            <h2>નીતિઓ પર અસર</h2>
            <p>આ ઘટનાની અસર આગામી નીતિઓ અને યોજનાઓ પર પડી શકે છે.</p>
            <h2>જનતા પર શું અસર?</h2>
            <p>સામાન્ય જનજીવન પર તેની અસર પડી શકે છે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>રાજકારણમાં {src_esc} ના આ સમાચારે નવી ચર્ચા શરૂ કરી છે.</p>
            <h2>કોણ કોણ પ્રભાવિત?</h2>
            <p>વિવિધ પક્ષો અને સંગઠનો પર તેની અસર પડશે.</p>
            <h2>આગળની રાહ</h2>
            <p>આગામી દિવસોમાં આ મુદ્દે મોટા નિર્ણયો લેવાઈ શકે છે.</p>
            """
        ],
        "commodity": [
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>કોમોડિટી બજારમાં {src_esc} ના આ સમાચાર સોનું-ચાંદી અને ઇંધણના ભાવો પર અસર કરી શકે છે.</p>
            <h2>ભાવ પર શું અસર?</h2>
            <p>આંતરરાષ્ટ્રીય બજાર અને સ્થાનિક પરિબળોના કારણે ભાવમાં ઉતાર-ચઢાવ રહી શકે છે.</p>
            <h2>શું કરવું?</h2>
            <p>ખરીદી કરતા પહેલા સ્થાનિક ભાવો ચકાસવા અને બજેટ બનાવવું ફાયદાકારક રહેશે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} ના અહેવાલ મુજબ કોમોડિટી બજારમાં મોટા ફેરફારો જોવા મળી શકે છે.</p>
            <h2>કઈ વસ્તુઓ પર અસર?</h2>
            <p>સોનું, ચાંદી, કાચું તેલ અને ખાદ્યતેલના ભાવો પર અસર પડી શકે છે.</p>
            <h2>ગ્રાહકો માટે સલાહ</h2>
            <p>જરૂરિયાત મુજબ ખરીદી કરવી અને ભાવોની સરખામણી કરવી જરૂરી છે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>કોમોડિટી માર્કેટમાં {src_esc} ના આ સમાચારે રોકાણકારોનું ધ્યાન ખેંચ્યું છે.</p>
            <h2>ભાવનું વલણ</h2>
            <p>આગામી દિવસોમાં ભાવોમાં ઉતાર-ચઢાવ રહી શકે છે.</p>
            <h2>રોકાણ માટે શું?</h2>
            <p>સાવધાનીથી રોકાણ કરવું અને નિષ્ણાતોની સલાહ લેવી જરૂરી છે.</p>
            """
        ],
        "general": [
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>આજના નિવેશકો માટે {src_esc} નું આ સમાચાર ખૂબ મહત્વનું છે.</p>
            <h2>બજાર પર શું અસર?</h2>
            <p>નિફ્ટી 50 અને સેન્સેક્સમાં આજે મોટા ઉતાર-ચઢાવ જોવા મળી રહ્યા છે.</p>
            <h2>નિવેશકો માટે સલાહ</h2>
            <p>શેરબજારમાં નિવેશ કરતી વખતે હંમેશા પોતાનું સંશોધન કરવું જોઈએ.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} ના અહેવાલ મુજબ આ સમાચારની અસર વ્યાપક રહી શકે છે.</p>
            <h2>મુખ્ય મુદ્દા</h2>
            <p>આ સમાચાર સામાન્ય જનજીવનથી લઈને અર્થતંત્ર સુધી અસર કરી શકે છે.</p>
            <h2>આગળની રાહ</h2>
            <p>આગામી દિવસોમાં વધુ માહિતી સામે આવશે તેમ જાણવા મળશે.</p>
            """,
            f"""
            <p><strong>{sf_esc}</strong></p>
            <p>આ સમાચાર {src_esc} દ્વારા પ્રકાશિત થયા છે અને ચર્ચાનું કેન્દ્ર બન્યા છે.</p>
            <h2>શું છે ખાસ?</h2>
            <p>આ સમાચારમાં દર્શાવેલા મુદ્દા આગામી સમયમાં મહત્વના બની શકે છે.</p>
            <h2>વધુ માહિતી</h2>
            <p>સંપૂર્ણ વિગત માટે મૂળ સ્રોતની લિંક પર જાઓ.</p>
            """
        ]
    }

    # ✅ જો bgmi/game હોય તો અલગ ટેમ્પલેટ
    if "bgmi" in title_lower or "game" in title_lower or "gaming" in title_lower or "update" in title_lower:
        full_article = f"""
            <p><strong>{sf_esc}</strong></p>
            <p>{src_esc} દ્વારા પ્રકાશિત આ સમાચાર ગેમિંગ જગત માટે ખૂબ મહત્વનો છે. ભારતીય ગેમર્સ માટે આ એક મોટા અપડેટ તરીકે જોવાય છે.</p>
            <h2>અપડેટમાં શું નવું છે?</h2>
            <p>આ નવા અપડેટમાં ગેમર્સને નવા મેપ્સ, હથિયારો અને સ્કિન જોવા મળશે. નવા થીમ્સ અને ઇવેન્ટ્સ ગેમર્સને લાંબા સમય સુધી ગેમ સાથે જોડી રાખવામાં મદદ કરશે.</p>
            <h2>કેવી રીતે ડાઉનલોડ કરવું?</h2>
            <p>તમે આ અપડેટને તમારા ફોનના એપ સ્ટોર પરથી સરળતાથી ડાઉનલોડ કરી શકો છો. જો અપડેટ ન દેખાય તો એપ સ્ટોરમાં જઈને રિફ્રેશ કરો.</p>
        """
    else:
        full_article = random.choice(templates_by_category[category])
    
    html_content = f"""<!DOCTYPE html>
<html lang="{SITE_LANG}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{t_esc} - {SITE_NAME}</title>
    <meta name="description" content="{s_esc}">
    <link rel="canonical" href="{page_url}">
    <meta property="og:title" content="{t_esc}">
    <meta property="og:description" content="{s_esc}">
    <meta property="og:url" content="{page_url}">
    <meta property="og:type" content="article">
    <meta property="og:image" content="{img_esc}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:image" content="{img_esc}">
    {structured_data}
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;700&display=swap" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Noto Sans Devanagari', Arial, sans-serif; background-color: #f4f6f8; color: #333; line-height: 1.8; }}
        .container {{ max-width: 800px; margin: 20px auto; padding: 0 15px; }}
        
        .header-top {{ background-color: #fff; padding: 12px 15px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #28a745; border-radius: 8px 8px 0 0; }}
        .logo-text {{ font-size: 22px; font-weight: bold; color: #222; text-decoration: none; }}
        .logo-text span {{ color: #28a745; }}
        .navbar {{ background-color: #28a745; padding: 10px 15px; display: flex; gap: 15px; overflow-x: auto; border-radius: 0 0 8px 8px; margin-bottom: 20px; }}
        .navbar a {{ color: white; font-weight: 600; font-size: 14px; white-space: nowrap; text-decoration: none; }}
        
        .article-box {{ background: #fff; padding: 25px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }}
        h1 {{ color: #222; font-size: 24px; margin-bottom: 15px; line-height: 1.4; }}
        h2 {{ color: #28a745; margin-top: 25px; margin-bottom: 15px; font-size: 20px; border-bottom: 1px solid #eee; padding-bottom: 5px; }}
        h3 {{ color: #007bff; margin-top: 20px; margin-bottom: 12px; font-size: 18px; }}
        p {{ color: #444; margin-bottom: 15px; font-size: 16px; text-align: justify; }}
        a {{ color: #007bff; }}
        
        .source-box {{ background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #28a745; font-size: 14px; color: #555; }}
        .back-btn {{ display: inline-block; background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 6px; margin-top: 20px; font-weight: 600; }}
        
        .copy-go-section, .share-section, .social-follow, .related-news {{ margin: 25px 0; padding: 20px; background: #fff; border-radius: 8px; border: 1px solid #ddd; text-align: center; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }}
        .copy-go-btn {{ background: #1877f2; color: white; padding: 12px 25px; border: none; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 16px; margin: 5px; }}
        .share-buttons, .follow-buttons {{ display: flex; gap: 10px; flex-wrap: wrap; justify-content: center; margin-top: 15px; }}
        .share-btn, .follow-btn {{ padding: 10px 18px; border-radius: 6px; text-decoration: none; color: white; font-weight: 600; font-size: 14px; }}
        .whatsapp {{ background: #25d366; }} .telegram {{ background: #0088cc; }} .facebook {{ background: #1877f2; }}
        .instagram {{ background: linear-gradient(45deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888); }}
        .instagram-follow {{ background: linear-gradient(45deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888); }}
        .related-news ul {{ list-style: none; padding-left: 0; text-align: left; }}
        .related-news li {{ margin-bottom: 10px; padding-left: 20px; position: relative; border-bottom: 1px dashed #eee; padding-bottom: 8px; }}
        .related-news li::before {{ content: "▸"; position: absolute; left: 0; color: #28a745; }}
        .related-news a {{ color: #333; font-weight: 500; text-decoration: none; }}
        
        footer {{ text-align: center; padding: 20px; color: #666; font-size: 13px; margin-top: 30px; border-top: 1px solid #ddd; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="header-top">
                <a href="../index.html" class="logo-text">भारत <span>न्यूज़</span></a>
            </div>
            <nav class="navbar">
                <a href="../index.html">होम (Home)</a>
                <a href="#">बिज़नेस (Business)</a>
                <a href="#">शेयर बाज़ार (Markets)</a>
                <a href="#">टेक्नोलॉजी (Tech)</a>
            </nav>
        </header>

        <main class="article-box">
            <img src="{img_esc}" alt="{t_esc}" style="width: 100%; border-radius: 8px; margin-bottom: 20px;" onerror="this.src='../market.jpg';">
            <h1>{t_esc}</h1>

            <div class="author-box" style="display:flex; align-items:center; gap:10px; margin:15px 0; padding:10px; background:#f8f9fa; border-radius:6px;">
                <div style="width:40px; height:40px; background:#28a745; border-radius:50%; display:flex; align-items:center; justify-content:center; color:white; font-weight:bold;">भ</div>
                <div>
                    <div style="font-weight:600; color:#222;">भारत न्यूज़ टीम</div>
                    <div style="font-size:12px; color:#777;">સંપાદક: भारत न्यूज़ ડેસ્ક | અપડેટ: {update_time} IST</div>
                </div>
            </div>

            <div class="source-box">📰 स्रोत: {src_esc} | 🕐 {dt_esc}</div>
            
            {full_article}
            
            <div class="source-box"><strong>मूल स्रोत:</strong> <a href="{lnk_esc}" target="_blank" rel="nofollow">पूरी न्यूज़ यहाँ पढ़ें →</a></div>

            <div style="font-size:12px; color:#888; margin-top:15px; padding:10px; background:#fff8e1; border-left:3px solid #ffc107; border-radius:4px;">
                ℹ️ <strong>नोट:</strong> यह समाचार AI की सहायता से हिंदी में संक्षिप्त किया गया है और मूल स्रोत पर आधारित है। कृपया पूरी जानकारी के लिए ऊपर दिए मूल स्रोत लिंक पर जाएं।
            </div>
            
            <a href="../index.html" class="back-btn">← होम पेज पर जाएं</a>
        </main>

        {copy_go_button}
        {share_buttons}
        {social_follow}
        {related_news}

        <footer>
            <p>© 2026 {SITE_NAME}. All rights reserved.</p>
        </footer>
    </div>
</body>
</html>"""

    with open(f'news/{filename}', 'w', encoding='utf-8') as f:
        f.write(html_content)
    return filename

# ═══════════════════════════════════════════════════════
# ═══ Index Page ═══
# ═══════════════════════════════════════════════════════
def generate_index_page(news_list, generated_files):
    top_5_html = ""
    for i in range(min(5, len(generated_files))):
        top_title = escape_html(news_list[i].get('title', ''))
        top_5_html += f'<li><a href="news/{generated_files[i]}" style="color: #333; text-decoration: none; font-weight: 500;">🔴 {top_title}</a></li>'

    news_cards = ""
    for news, filename in zip(news_list, generated_files):
        title = escape_html(news.get('title', ''))
        summary = escape_html(news.get('summary', '')[:150])
        source = escape_html(news.get('source', ''))
        date = escape_html(news.get('date', ''))
        
        img_url = escape_html(news.get('image', f"{SITE_URL}/market.jpg"))

        news_cards += f'''
        <article class="news-card">
            <div class="news-flex">
                <img src="{img_url}" alt="{title}" onerror="this.src='market.jpg';">
                <div class="news-content">
                    <h2><a href="news/{filename}">{title}</a></h2>
                    <div class="news-meta">📰 {source} | 🕐 {date}</div>
                </div>
            </div>
            <p class="news-desc">{summary}...</p>
            <a href="news/{filename}" class="read-more">पूरी खबर पढ़ें →</a>
        </article>
        '''

    html_content = f"""<!DOCTYPE html>
<html lang="{SITE_LANG}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{SITE_NAME} - भारतीय शेयर बाजार की ताज़ा हिंदी अपडेट्स</title>
    <link rel="canonical" href="{SITE_URL}/">
    <link rel="alternate" type="application/rss+xml" title="RSS Feed" href="{SITE_URL}/rss.xml">
    <meta property="og:title" content="{SITE_NAME}">
    <meta property="og:description" content="भारतीय शेयर बाजार और बिजनेस की ताज़ा हिंदी अपडेट्स">
    <meta property="og:image" content="{SITE_URL}/market.jpg">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:image" content="{SITE_URL}/market.jpg">
    
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;700&display=swap" rel="stylesheet">
    
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Noto Sans Devanagari', Arial, sans-serif; background-color: #f4f6f8; color: #333; line-height: 1.6; transition: background 0.3s, color 0.3s; }}
        a {{ text-decoration: none; }}
        .container {{ max-width: 800px; margin: 20px auto; padding: 0 15px; }}

        .header-top {{ background-color: #fff; padding: 12px 15px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #28a745; border-radius: 8px 8px 0 0; }}
        .logo-area {{ display: flex; align-items: center; gap: 10px; }}
        .logo-area img {{ width: 40px; height: 40px; border-radius: 5px; }}
        .logo-text {{ font-size: 22px; font-weight: bold; color: #222; }}
        .logo-text span {{ color: #28a745; }}
        .theme-toggle {{ background: none; border: 1px solid #ddd; padding: 5px 10px; border-radius: 5px; font-size: 18px; cursor: pointer; }}

        .navbar {{ background-color: #28a745; padding: 10px 15px; display: flex; gap: 15px; overflow-x: auto; border-radius: 0 0 8px 8px; margin-bottom: 20px; }}
        .navbar a {{ color: white; font-weight: 600; font-size: 14px; white-space: nowrap; }}
        .navbar a:hover {{ text-decoration: underline; }}

        .app-download-banner {{ background: #fff; border: 1px solid #ddd; border-left: 5px solid #1877f2; border-radius: 8px; padding: 15px; margin-bottom: 20px; text-align: center; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }}
        .app-text h3 {{ color: #1877f2; font-size: 18px; margin-bottom: 5px; }}
        .app-text p {{ color: #555; font-size: 14px; margin-bottom: 15px; }}
        .app-buttons {{ display: flex; justify-content: center; gap: 10px; flex-wrap: wrap; }}
        .btn-online, .btn-download {{ display: inline-block; padding: 10px 20px; border-radius: 6px; font-weight: bold; font-size: 14px; color: white; transition: 0.2s; }}
        .btn-online {{ background: #00c853; }}
        .btn-download {{ background: #1877f2; }}

        .social-links {{ display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; margin: 20px 0; }}
        .social-links a {{ padding: 8px 15px; border-radius: 6px; color: white; font-weight: 600; font-size: 13px; }}
        .social-links .wa {{ background: #25d366; }} 
        .social-links .tg {{ background: #0088cc; }} 
        .social-links .fb {{ background: #1877f2; }}
        .social-links .ig {{ background: linear-gradient(45deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888); }}

        .top-5-box {{ background: #fff; padding: 20px; border-radius: 8px; margin-bottom: 25px; border-left: 5px solid #ff6b6b; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }}
        .top-5-box h3 {{ color: #d32f2f; margin-bottom: 10px; font-size: 18px; }}
        .top-5-box ul {{ list-style-type: none; padding-left: 0; }}
        .top-5-box li {{ margin-bottom: 10px; font-size: 15px; line-height: 1.5; border-bottom: 1px dashed #eee; padding-bottom: 8px; }}
        .top-5-box li:last-child {{ border-bottom: none; }}
        .top-5-box a:hover {{ color: #28a745; }}

        .section-title {{ font-size: 20px; color: #222; margin-bottom: 15px; border-left: 4px solid #28a745; padding-left: 10px; }}
        .news-card {{ background: #fff; border: 1px solid #e0e0e0; border-radius: 8px; padding: 15px; margin-bottom: 15px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); transition: 0.2s; }}
        .news-flex {{ display: flex; gap: 15px; align-items: flex-start; }}
        .news-flex img {{ width: 100px; height: 80px; object-fit: cover; border-radius: 6px; flex-shrink: 0; }}
        .news-content h2 {{ font-size: 16px; margin-bottom: 8px; line-height: 1.4; }}
        .news-content h2 a {{ color: #222; }}
        .news-meta {{ color: #777; font-size: 12px; margin-bottom: 10px; }}
        .news-desc {{ color: #555; font-size: 14px; margin-bottom: 10px; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
        .read-more {{ display: inline-block; color: #007bff; font-weight: 600; font-size: 14px; }}
        .read-more:hover {{ text-decoration: underline; }}

        footer {{ text-align: center; padding: 20px; color: #666; font-size: 13px; margin-top: 30px; border-top: 1px solid #ddd; }}
        footer a {{ color: #007bff; }}

        body.dark-mode {{ background-color: #121212; color: #e0e0e0; }}
        body.dark-mode .header-top, body.dark-mode .app-download-banner, body.dark-mode .top-5-box, body.dark-mode .news-card {{ background-color: #1e1e1e; border-color: #333; }}
        body.dark-mode .logo-text {{ color: #fff; }}
        body.dark-mode .theme-toggle {{ color: #fff; border-color: #555; }}
        body.dark-mode .news-content h2 a {{ color: #e0e0e0; }}
        body.dark-mode .news-desc {{ color: #aaa; }}
        body.dark-mode .top-5-box a {{ color: #e0e0e0; }}
        body.dark-mode .top-5-box li {{ border-bottom-color: #333; }}
        body.dark-mode footer {{ border-top-color: #333; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="header-top">
                <div class="logo-area">
                    <img src="icon.png" alt="{SITE_NAME}">
                    <h1 class="logo-text">भारत <span>न्यूज़</span></h1>
                </div>
                <button class="theme-toggle" onclick="toggleTheme()" id="theme-btn">🌙</button>
            </div>
            <nav class="navbar">
                <a href="/">होम (Home)</a>
                <a href="#">बिज़नेस (Business)</a>
                <a href="#">शेयर बाज़ार (Markets)</a>
                <a href="#">टेक्नोलॉजी (Tech)</a>
            </nav>
        </header>

        <div class="app-download-banner">
            <div class="app-text">
                <h3>📱 Dravy's English Learning App</h3>
                <p>ધોરણ 7 ના વિદ્યાર્થીઓ માટે અંગ્રેજી શીખવા માટેની શ્રેષ્ઠ એપ.</p>
            </div>
            <div class="app-buttons">
                <a href="https://mybharatnews.github.io/kids-activity-app/" target="_blank" class="btn-online">🌐 ઓનલાઇન ખોલો</a>
                <a href="https://mybharatnews.github.io/kids-activity-app/" download class="btn-download">⬇️ ઓફલાઇન ડાઉનલોડ કરો</a>
            </div>
        </div>

        <div class="top-5-box">
            <h3>🔥 आज के टॉप 5 समाचार</h3>
            <ul>
                {top_5_html}
            </ul>
        </div>

        <div class="social-links">
            <a href="{WHATSAPP_CHANNEL}" target="_blank" class="wa">💬 WhatsApp</a>
            <a href="{TELEGRAM_CHANNEL}" target="_blank" class="tg">📢 Telegram</a>
            <a href="{FACEBOOK_PAGE}" target="_blank" class="fb">📘 Facebook</a>
            <a href="{INSTAGRAM_PAGE}" target="_blank" class="ig">📸 Instagram</a>
        </div>

        <h2 class="section-title">ताज़ा खबरें (Latest News)</h2>
        
        {news_cards}

        <footer>
            <p style="margin-bottom: 10px;">
                <a href="about.html">About Us</a> | 
                <a href="contact.html">Contact Us</a> | 
                <a href="privacy.html">Privacy Policy</a> | 
                <a href="disclaimer.html">Disclaimer</a>
            </p>
            <p>© 2026 {SITE_NAME}. All rights reserved.</p>
            <p>📡 <a href="rss.xml">RSS Feed</a> | 🗺️ <a href="sitemap.xml">Sitemap</a></p>
        </footer>
    </div>

    <script>
        function toggleTheme() {{
            document.body.classList.toggle('dark-mode');
            const btn = document.getElementById('theme-btn');
            if(document.body.classList.contains('dark-mode')) {{
                btn.innerHTML = '☀️';
                localStorage.setItem('theme', 'dark');
            }} else {{
                btn.innerHTML = '🌙';
                localStorage.setItem('theme', 'light');
            }}
        }}
        if (localStorage.getItem('theme') === 'dark') {{
            document.body.classList.add('dark-mode');
            document.getElementById('theme-btn').innerHTML = '☀️';
        }}
    </script>
</body>
</html>"""

    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html_content)


# ═══════════════════════════════════════════════════════
# ═══ Sitemaps & Feeds ═══
# ═══════════════════════════════════════════════════════

def generate_sitemap(generated_files):
    today = datetime.now(IST).strftime('%Y-%m-%d')
    all_news_files = set(os.path.basename(f) for f in glob.glob('news/*.html'))
    all_news_files.update(generated_files)
    sorted_files = sorted(all_news_files, reverse=True)
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/news/{f}" for f in sorted_files]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for url in urls:
        sitemap += f'    <url>\n        <loc>{escape_xml(url)}</loc>\n        <lastmod>{today}</lastmod>\n    </url>\n'
    sitemap += '</urlset>'
    with open('sitemap.xml', 'w', encoding='utf-8') as f: 
        f.write(sitemap)
    print(f"🗺️ sitemap.xml માં કુલ {len(urls)} URL ઉમેરાયા")

def generate_news_sitemap(news_list, generated_files):
    cutoff = datetime.now(IST) - timedelta(days=NEWS_SITEMAP_DAYS)
    today = datetime.now(IST).strftime('%Y-%m-%d')
    eligible = []
    for i, news in enumerate(news_list):
        if i >= len(generated_files): break
        dt = parse_date_ist(news.get('date', ''))
        if dt < cutoff:
            continue
        eligible.append((news, generated_files[i], dt))
    eligible = eligible[:1000]

    news_sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
    for news, filename, dt in eligible:
        title = escape_xml(news.get('title', '')[:110])
        page_url = f"{SITE_URL}/news/{filename}"
        news_sitemap += f'''  <url>\n    <loc>{escape_xml(page_url)}</loc>\n    <lastmod>{today}</lastmod>\n    <news:news>\n      <news:publication><news:name>{escape_xml(SITE_NAME)}</news:name><news:language>hi</news:language></news:publication>\n      <news:publication_date>{dt.isoformat()}</news:publication_date>\n      <news:title>{title}</news:title>\n    </news:news>\n  </url>\n'''
    news_sitemap += '</urlset>'
    with open('news-sitemap.xml', 'w', encoding='utf-8') as f: f.write(news_sitemap)

def generate_sitemap_index():
    today = datetime.now(IST).strftime('%Y-%m-%d')
    idx = '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for name in ['sitemap.xml', 'news-sitemap.xml']:
        idx += f'  <sitemap>\n    <loc>{SITE_URL}/{name}</loc>\n    <lastmod>{today}</lastmod>\n  </sitemap>\n'
    idx += '</sitemapindex>'
    with open('sitemap_index.xml', 'w', encoding='utf-8') as f: f.write(idx)

def generate_robots():
    robots = "User-agent: *\n"
    robots += "Allow: /\n"
    robots += "Disallow: /news_index.json\n"
    robots += "Disallow: /news_data.json\n\n"
    robots += "User-agent: Googlebot-News\n"
    robots += "Allow: /\n\n"
    robots += f"Sitemap: {SITE_URL}/sitemap.xml\n"
    robots += f"Sitemap: {SITE_URL}/news-sitemap.xml\n"
    robots += f"Sitemap: {SITE_URL}/sitemap_index.xml\n"
    with open('robots.txt', 'w', encoding='utf-8') as f:
        f.write(robots)

def generate_rss(news_list, generated_files):
    now = email.utils.format_datetime(datetime.now(IST))
    rss_items = ""
    for news, filename in zip(news_list, generated_files):
        page_url = f"{SITE_URL}/news/{filename}"
        pub_date = email.utils.format_datetime(parse_date_ist(news.get('date', '')))
        rss_items += f'''    <item>\n      <title>{escape_xml(news.get('title', ''))}</title>\n      <link>{escape_xml(page_url)}</link>\n      <description>{escape_xml(news.get('summary', '')[:300])}</description>\n      <pubDate>{pub_date}</pubDate>\n      <guid>{escape_xml(page_url)}</guid>\n    </item>\n'''
    rss = f'''<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n  <channel>\n    <title>{escape_xml(SITE_NAME)} - શેર બજારની તાજી હિન્દી અપડેટ્સ</title>\n    <link>{SITE_URL}/</link>\n    <description>શેર બજાર, બિઝનેસ અને અર્થતંત્રની તાજી હિન્દી અપડેટ્સ</description>\n    <language>hi-in</language>\n    <lastBuildDate>{now}</lastBuildDate>\n    <atom:link href="{SITE_URL}/rss.xml" rel="self" type="application/rss+xml"/>\n{rss_items}  </channel>\n</rss>'''
    with open('rss.xml', 'w', encoding='utf-8') as f: f.write(rss)


# ═══════════════════════════════════════════════════════
# ═══ Main ═══
# ═══════════════════════════════════════════════════════
def cleanup_old_news_files(keep_files, max_age_days=90):
    if not os.path.exists('news'):
        return
    keep_set = set(keep_files)
    cutoff = datetime.now(IST) - timedelta(days=max_age_days)
    deleted = 0
    kept = 0
    for filename in glob.glob('news/*.html'):
        basename = os.path.basename(filename)
        if basename in keep_set:
            kept += 1
            continue
        try:
            mtime = datetime.fromtimestamp(os.path.getmtime(filename), tz=IST)
            if mtime < cutoff:
                os.remove(filename)
                deleted += 1
            else:
                kept += 1
        except Exception as e:
            print(f"⚠️ {basename} ડિલીટ કરવામાં એરર: {e}")
    print(f"🗑️ જૂની ફાઇલો ડિલીટ: {deleted}, રાખેલી: {kept}")


def main():
    if not os.path.exists('news_data.json'):
        print("❌ news_data.json મળી નથી!")
        return
    with open('news_data.json', 'r', encoding='utf-8') as f:
        news_list = json.load(f)
    now_ist = datetime.now(IST)
    for news in news_list:
        try:
            dt = parse_date_ist(news.get('date', ''))
            if dt > now_ist + timedelta(hours=1):
                news['date'] = now_ist.strftime("%d-%m-%Y %H:%M")
        except:
            pass
    print(f"📰 કુલ {len(news_list)} ન્યૂઝ મળ્યા")
    top_news = news_list[:MAX_NEWS]
    generated = []
    for i, news in enumerate(top_news):
        try:
            filename = generate_article_page(news, i, top_news)
            generated.append(filename)
            print(f"✅ [{i+1}] {filename}")
        except Exception as e:
            print(f"❌ [{i+1}] એરર: {e}")
    print(f"\n🎉 કુલ {len(generated)} પેજ બન્યા!")
    cleanup_old_news_files(generated, max_age_days=90)
    with open('news_index.json', 'w', encoding='utf-8') as f:
        json.dump(generated, f, ensure_ascii=False, indent=4)
    generate_index_page(top_news, generated)
    generate_sitemap(generated)
    generate_news_sitemap(top_news, generated)
    generate_sitemap_index()
    generate_robots()
    generate_rss(top_news, generated)
    print("\n✅ બધું તૈયાર! 🎉")


if __name__ == "__main__":
    main()
