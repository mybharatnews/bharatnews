import feedparser
import datetime
import json
import time
import re
import os
import requests
import random
from google import genai
from google.genai import types

# ═══════════════════════════════════════
# RSS फ़ीड ग्रुप (हर 4 घंटे - 6 स्लॉट)
# ═══════════════════════════════════════
RSS_SCHEDULE = {
    "00:30": [
        "https://www.moneycontrol.com/rss/business.xml",
        "https://www.livemint.com/rss/news",
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://feeds.feedburner.com/ndtvnews-india-news",
    ],
    "04:30": [
        "https://www.thehindubusinessline.com/markets/feeder/default.rss",
        "https://www.moneycontrol.com/rss/marketreports.xml",
        "https://www.livemint.com/rss/markets",
        "https://www.indiatoday.in/rss/1206514",
    ],
    "08:30": [
        "https://www.moneycontrol.com/rss/economy.xml",
        "https://economictimes.indiatimes.com/economy/rssfeeds/1373380680.cms",
        "https://www.livemint.com/rss/industry",
        "https://zeenews.india.com/rss/india-national-news.xml",
    ],
    "12:30": [
        "https://www.zeebiz.com/rss/markets.xml",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://www.livemint.com/rss/companies",
        "https://feeds.feedburner.com/ndtvnews-india-news",
    ],
    "16:30": [
        "https://www.moneycontrol.com/rss/results.xml",
        "https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms",
        "https://www.livemint.com/rss/money",
        "https://www.indiatoday.in/rss/1206514",
    ],
    "20:30": [
        "https://www.moneycontrol.com/rss/iponews.xml",
        "https://www.livemint.com/rss/technology",
        "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms",
        "https://zeenews.india.com/rss/india-national-news.xml",
    ],
}

# ═══════════════════════════════════════
# Gemini API सेटअप
# ═══════════════════════════════════════
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

MODEL_ID = "gemini-3.5-flash-lite"

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

SENT_FILE = "sent_news.json"
NEWS_FILE = "news_data.json"

# ═══════════════════════════════════════
# સહાયક ફંક્શન્સ
# ═══════════════════════════════════════
def clean_html(text):
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text).strip()

def get_image_url(entry):
    """RSS એન્ટ્રીમાંથી ઈમેજની લિંક શોધો"""
    if hasattr(entry, 'media_content') and entry.media_content:
        for media in entry.media_content:
            if 'url' in media:
                return media['url']
    
    if hasattr(entry, 'media_thumbnail') and entry.media_thumbnail:
        for media in entry.media_thumbnail:
            if 'url' in media:
                return media['url']
    
    if hasattr(entry, 'enclosures') and entry.enclosures:
        for enc in entry.enclosures:
            if 'image' in enc.get('type', '') or 'href' in enc:
                return enc.get('href')
    
    summary = entry.get('summary', entry.get('description', ''))
    if summary:
        match = re.search(r'<img[^>]+src="([^">]+)"', summary)
        if match:
            return match.group(1)

    return f"https://mybharatnews.github.io/bharatnews/market.jpg"

def load_sent_news():
    if os.path.exists(SENT_FILE):
        with open(SENT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            return set(data)
        cutoff = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%Y-%m-%d")
        filtered = {k: v for k, v in data.items() if v >= cutoff}
        sorted_items = sorted(filtered.items(), key=lambda x: x[1], reverse=True)[:2000]
        return set(k for k, v in sorted_items)
    return set()

def save_sent_news(sent_set):
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    sent_data = {link: today for link in sent_set}
    cutoff = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%Y-%m-%d")
    sent_data = {k: v for k, v in sent_data.items() if v >= cutoff}
    sorted_items = sorted(sent_data.items(), key=lambda x: x[1], reverse=True)[:2000]
    sent_data = dict(sorted_items)
    with open(SENT_FILE, 'w', encoding='utf-8') as f:
        json.dump(sent_data, f, ensure_ascii=False, indent=4)

def load_existing_news():
    if os.path.exists(NEWS_FILE):
        with open(NEWS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        clean_news = []
        for n in data:
            if n.get('image') and str(n.get('image')).strip() != '':
                clean_news.append(n)
        return clean_news
    return []

def get_source_name(url):
    try:
        domain = url.split('/')[2].replace('www.', '')
        if 'moneycontrol' in domain: return 'Moneycontrol'
        elif 'livemint' in domain: return 'Livemint'
        elif 'economictimes' in domain: return 'Economic Times'
        elif 'zeebiz' in domain: return 'Zee Business'
        elif 'thehindubusinessline' in domain: return 'Hindu Business Line'
        elif 'ndtv' in domain: return 'NDTV'
        elif 'indiatoday' in domain: return 'India Today'
        elif 'zeenews' in domain: return 'Zee News'
        else: return domain
    except Exception:
        return 'Bharat News'

def send_to_telegram(title, link, summary, source):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False

    message = f"""📰 <b>{title}</b>

{summary[:200]}...

🔗 <a href="{link}">पूरी ख़बर पढ़ें</a>

📌 स्रोत: {source}"""

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'HTML',
        'disable_web_page_preview': False
    }

    try:
        response = requests.post(url, data=payload, timeout=10)
        return response.status_code == 200
    except Exception:
        return False

def get_rss_urls_for_now():
    now = datetime.datetime.now()
    current_time = now.strftime("%H:%M")
    schedule_times = sorted(RSS_SCHEDULE.keys())

    if current_time in RSS_SCHEDULE:
        return RSS_SCHEDULE[current_time]

    current_minutes = now.hour * 60 + now.minute
    closest_slot = None
    min_diff = 999

    for time_str in schedule_times:
        h, m = map(int, time_str.split(':'))
        slot_minutes = h * 60 + m
        diff = abs(current_minutes - slot_minutes)
        if diff < min_diff:
            min_diff = diff
            closest_slot = time_str

    return RSS_SCHEDULE[closest_slot] if closest_slot else list(RSS_SCHEDULE.values())[0]

# ✅ નવું ફંક્શન: બે ટાઇટલ કેટલા સરખા છે તે ચેક કરો
def titles_are_similar(t1, t2, threshold=0.65):
    """બે ટાઇટલના શબ્દોની સરખામણી કરીને સિમિલારિટી ચેક કરો"""
    if not t1 or not t2:
        return False
    words1 = set(t1.lower().split())
    words2 = set(t2.lower().split())
    if not words1 or not words2:
        return False
    common = words1 & words2
    similarity = len(common) / min(len(words1), len(words2))
    return similarity >= threshold

# ✅ સુધારેલું Gemini પ્રોમ્પ્ટ ફંક્શન (વધુ વિગતવાર અને માનવીય)
def rewrite_news_with_gemini(title_en, summary_en):
    if not client:
        return None, None

    prompt = f"""आप एक अनुभवी और वरिष्ठ हिंदी पत्रकार हैं। नीचे अंग्रेज़ी में एक समाचार दिया गया है। आपको इसे हिंदी में एक आकर्षक, विस्तृत और उपयोगी लेख के रूप में लिखना है, जैसा कोई अनुभवी पत्रकार लिखता है।

**नीचे दिए गए निर्देशों का सख्ती से पालन करें:**

1. **शीर्षक (Title):** छोटा, आकर्षक और क्लिक करने योग्य हो (15-20 शब्द)। इसे ऐसे लिखें कि पाठक जानना चाहे कि आगे क्या है।
2. **मुख्य समाचार (Main Summary):** 160-200 शब्दों में मुख्य घटना को सरल, स्पष्ट और विस्तृत हिंदी में लिखें। भाषा बिल्कुल इंसानी होनी चाहिए, AI जैसी रोबोटिक नहीं। तथ्यों को क्रम से रखें और पाठक को पूरी जानकारी दें।
3. **हमारा विश्लेषण (Our Analysis):** एक नया पैराग्राफ जोड़ें जिसकी शुरुआत "**हमारा विश्लेषण:**" से हो। इसमें 3-4 वाक्यों में बताएं कि इस खबर का आम आदमी, निवेशकों, बाजार या देश पर क्या असर पड़ेगा। (यह हिस्सा सबसे महत्वपूर्ण है, इसे बिल्कुल असली पत्रकार की तरह लिखें)।
4. **अतिरिक्त जानकारी (Additional Context):** यदि संभव हो तो 2-3 वाक्यों में इस खबर से जुड़ी पृष्ठभूमि या आगे की संभावनाएं बताएं, जिससे पाठक को पूरा संदर्भ मिल सके।
5. **तथ्य (Facts):** कोई भी झूठी जानकारी न जोड़ें। जो तथ्य दिए गए हैं, उन्हीं के आधार पर लिखें।

**अंग्रेज़ी शीर्षक:** {title_en}
**अंग्रेज़ी सारांश:** {summary_en}

केवल JSON फ़ॉर्मेट में जवाब दें, जिसमें "title" और "summary" फ़ील्ड हों, दोनों शुद्ध हिंदी में।"""

    try:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "title": types.Schema(type=types.Type.STRING),
                        "summary": types.Schema(type=types.Type.STRING),
                    },
                    required=["title", "summary"],
                ),
                temperature=0.7,
            ),
        )

        if not response.text:
            print("⚠️ Gemini ने खाली जवाब दिया")
            return None, None

        result = json.loads(response.text)
        title_hi = result.get("title", "").strip()
        summary_hi = result.get("summary", "").strip()

        if title_hi and summary_hi:
            return title_hi, summary_hi

        return None, None

    except Exception as e:
        print(f"Gemini Error: {e}")
        return None, None


def fetch_and_translate_news():
    rss_urls = get_rss_urls_for_now()
    all_entries = []
    for url in rss_urls:
        try:
            feed = feedparser.parse(url)
            entries_from_feed = feed.entries[:4]
            all_entries.extend(entries_from_feed)
        except Exception:
            continue

    print(f"\n📊 कुल {len(all_entries)} समाचार मिले")

    seen_links = set()
    unique_entries = []
    for entry in all_entries:
        if entry.link not in seen_links:
            seen_links.add(entry.link)
            unique_entries.append(entry)

    print(f"🔍 डुप्लिकेट लिंक हटाने के बाद: {len(unique_entries)} यूनिक समाचार\n")

    sent_news = load_sent_news()
    existing_news = load_existing_news()

    for n in existing_news:
        sent_news.add(n.get('link', ''))

    # ✅ હાલના ટાઇટલની યાદી બનાવો (સિમિલારિટી ચેક માટે)
    existing_titles = []
    for n in existing_news:
        t = n.get('title', '').strip()
        if t:
            existing_titles.append(t)

    new_news = []
    sent_count = 0
    max_telegram = 5
    processed_links = set()
    processed_titles = []

    for entry in unique_entries[:30]:
        title_en = entry.title
        link = entry.link
        summary_en = clean_html(entry.get('summary', entry.get('description', '')))
        summary_en = summary_en[:500]

        if link in processed_links or link in sent_news:
            continue

        if not summary_en:
            summary_en = title_en

        published = entry.get('published_parsed')
        if published:
            news_date = datetime.datetime(*published[:6]).strftime("%d-%m-%Y %H:%M")
        else:
            news_date = datetime.datetime.now().strftime("%d-%m-%Y %H:%M")

        source_name = get_source_name(link)
        image_url = get_image_url(entry)

        title_hi, summary_hi = rewrite_news_with_gemini(title_en, summary_en)

        if not title_hi or len(title_hi) < 15:
            print(f"⏩ Gemini से लेख नहीं बना: {title_en[:30]}...")
            continue

        # ✅ સિમિલારિટી ચેક (existing + processed)
        is_dup = False
        for ex_title in existing_titles + processed_titles:
            if titles_are_similar(title_hi, ex_title):
                print(f"🔁 સિમિલર ટાઇટલ સ્કિપ: {title_hi[:45]}...")
                is_dup = True
                break
        if is_dup:
            continue

        print(f"✅ [{source_name}] {title_hi[:45]}...")

        news_item = {
            "title": title_hi,
            "summary": summary_hi,
            "link": link,
            "source": source_name,
            "date": news_date,
            "image": image_url
        }
        new_news.append(news_item)
        processed_links.add(link)
        processed_titles.append(title_hi)
        sent_news.add(link)

        if sent_count < max_telegram:
            success = send_to_telegram(title_hi, link, summary_hi, source_name)
            if success:
                sent_count += 1
            time.sleep(2)

        if len(new_news) >= 15:
            break

    cutoff_date = datetime.datetime.now() - datetime.timedelta(days=3)
    all_news = new_news + existing_news
    filtered_news = []
    for n in all_news:
        try:
            news_dt = datetime.datetime.strptime(n['date'], "%d-%m-%Y %H:%M")
            if news_dt > cutoff_date:
                filtered_news.append(n)
        except Exception:
            filtered_news.append(n)

    final_news = []
    seen_final_links = set()
    final_titles = []
    for n in filtered_news:
        link_key = n['link']
        title_val = n.get('title', '').strip()
        if link_key in seen_final_links:
            continue
        if title_val:
            dup = False
            for t in final_titles:
                if titles_are_similar(title_val, t):
                    dup = True
                    break
            if dup:
                continue
        seen_final_links.add(link_key)
        if title_val:
            final_titles.append(title_val)
        final_news.append(n)

    final_news = final_news[:30]

    save_sent_news(sent_news)

    print(f"\n📝 नए समाचार: {len(new_news)}")
    print(f"📚 वेबसाइट पर कुल: {len(final_news)}")

    return final_news


if __name__ == "__main__":
    news = fetch_and_translate_news()
    with open(NEWS_FILE, 'w', encoding='utf-8') as f:
        json.dump(news, f, ensure_ascii=False, indent=4)
    print(f"\n🎉 कुल {len(news)} समाचार सेव हो गए!")
