import feedparser
import datetime
import json
import time
import re
import os
import requests
from google import genai
from google.genai import types

# ═══════════════════════════════════════
# RSS फ़ीड ग्रुप (हर 2 घंटे - 12 स्लॉट)
# ═══════════════════════════════════════
RSS_SCHEDULE = {
    "00:30": [
        "https://www.moneycontrol.com/rss/business.xml",
        "https://www.livemint.com/rss/news",
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://feeds.feedburner.com/ndtvnews-india-news",
    ],
    "02:30": [
        "https://www.thehindubusinessline.com/markets/feeder/default.rss",
        "https://www.moneycontrol.com/rss/marketreports.xml",
        "https://www.livemint.com/rss/markets",
        "https://www.indiatoday.in/rss/1206514",
    ],
    "04:30": [
        "https://www.moneycontrol.com/rss/economy.xml",
        "https://economictimes.indiatimes.com/economy/rssfeeds/1373380680.cms",
        "https://www.livemint.com/rss/industry",
        "https://zeenews.india.com/rss/india-national-news.xml",
    ],
    "06:30": [
        "https://www.zeebiz.com/rss/markets.xml",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://www.livemint.com/rss/companies",
        "https://feeds.feedburner.com/ndtvnews-india-news",
    ],
    "08:30": [
        "https://www.moneycontrol.com/rss/results.xml",
        "https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms",
        "https://www.livemint.com/rss/money",
        "https://www.indiatoday.in/rss/1206514",
    ],
    "10:30": [
        "https://www.moneycontrol.com/rss/iponews.xml",
        "https://www.livemint.com/rss/technology",
        "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms",
        "https://zeenews.india.com/rss/india-national-news.xml",
    ],
    "12:30": [
        "https://www.moneycontrol.com/rss/business.xml",
        "https://www.livemint.com/rss/news",
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://feeds.feedburner.com/ndtvnews-india-news",
    ],
    "14:30": [
        "https://www.thehindubusinessline.com/markets/feeder/default.rss",
        "https://www.moneycontrol.com/rss/marketreports.xml",
        "https://www.livemint.com/rss/markets",
        "https://www.indiatoday.in/rss/1206514",
    ],
    "16:30": [
        "https://www.moneycontrol.com/rss/economy.xml",
        "https://economictimes.indiatimes.com/economy/rssfeeds/1373380680.cms",
        "https://www.livemint.com/rss/industry",
        "https://zeenews.india.com/rss/india-national-news.xml",
    ],
    "18:30": [
        "https://www.zeebiz.com/rss/markets.xml",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://www.livemint.com/rss/companies",
        "https://feeds.feedburner.com/ndtvnews-india-news",
    ],
    "20:30": [
        "https://www.moneycontrol.com/rss/results.xml",
        "https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms",
        "https://www.livemint.com/rss/money",
        "https://www.indiatoday.in/rss/1206514",
    ],
    "22:30": [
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


def clean_html(text):
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text).strip()


def load_sent_news():
    if os.path.exists(SENT_FILE):
        with open(SENT_FILE, 'r', encoding='utf-8') as f:
            return set(json.load(f))
    return set()


def save_sent_news(sent_set):
    sent_list = list(sent_set)[-500:]
    with open(SENT_FILE, 'w', encoding='utf-8') as f:
        json.dump(sent_list, f, ensure_ascii=False, indent=4)


def load_existing_news():
    if os.path.exists(NEWS_FILE):
        with open(NEWS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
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

    message = f"""📰 *{title}*

{summary[:200]}...

🔗 [पूरी ख़बर पढ़ें]({link})

📌 स्रोत: {source}"""

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'Markdown',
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
        if diff < min_diff and diff <= 60:
            min_diff = diff
            closest_slot = time_str

    if closest_slot:
        return RSS_SCHEDULE[closest_slot]

    return RSS_SCHEDULE["12:30"]


def rewrite_news_with_gemini(title_en, summary_en):
    """Gemini AI का उपयोग करके समाचार को हिंदी में फिर से लिखें"""
    if not client:
        return None, None

    prompt = f"""आप एक हिंदी न्यूज़ एडिटर हैं। नीचे अंग्रेज़ी में एक समाचार का शीर्षक और सारांश दिया गया है।
आपको इसे हिंदी में ऐसे लिखना है कि यह बिल्कुल नया लगे (Paraphrase), लेकिन अर्थ न बदले।

अंग्रेज़ी शीर्षक: {title_en}
अंग्रेज़ी सारांश: {summary_en}

केवल JSON फ़ॉर्मेट में जवाब दें, जिसमें "title" और "summary" फ़ील्ड हों, दोनों हिंदी में।"""

    try:
        # नए SDK में config को types.GenerateContentConfig के रूप में पास करें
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
                temperature=0.4,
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

    print(f"🔍 डुप्लिकेट हटाने के बाद: {len(unique_entries)} यूनिक समाचार\n")

    sent_news = load_sent_news()
    existing_news = load_existing_news()

    new_news = []
    sent_count = 0
    max_telegram = 5
    processed_links = set()

    for entry in unique_entries[:30]:
        title_en = entry.title
        link = entry.link
        summary_en = clean_html(entry.get('summary', entry.get('description', '')))
        summary_en = summary_en[:500]

        if link in processed_links or link in sent_news:
            continue

        # 🛑 छोटे समाचार स्किप करें
        if len(title_en) < 35:
            continue

        source_name = get_source_name(link)

        # ✨ Gemini AI से समाचार हिंदी में फिर से लिखें
        title_hi, summary_hi = rewrite_news_with_gemini(title_en, summary_en)

        if not title_hi:
            print(f"⏩ Gemini से लेख नहीं बना: {title_en[:30]}...")
            continue

        print(f"✅ [{source_name}] {title_hi[:45]}...")

        news_item = {
            "title": title_hi,
            "summary": summary_hi,
            "link": link,
            "source": source_name,
            "date": datetime.datetime.now().strftime("%d-%m-%Y %H:%M")
        }
        new_news.append(news_item)
        processed_links.add(link)

        if sent_count < max_telegram:
            success = send_to_telegram(title_hi, link, summary_hi, source_name)
            if success:
                sent_news.add(link)
                sent_count += 1
            time.sleep(2)

        if len(new_news) >= 15:
            break

    all_news = new_news + existing_news
    all_news = all_news[:30]

    save_sent_news(sent_news)

    print(f"\n📝 नए समाचार: {len(new_news)}")
    print(f"📚 वेबसाइट पर कुल: {len(all_news)}")

    return all_news


if __name__ == "__main__":
    news = fetch_and_translate_news()
    with open(NEWS_FILE, 'w', encoding='utf-8') as f:
        json.dump(news, f, ensure_ascii=False, indent=4)
    print(f"\n🎉 कुल {len(news)} समाचार सेव हो गए!")
