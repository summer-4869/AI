import hashlib
import random
import requests
import time
import feedparser
from datetime import datetime, timedelta
import json
import re
import os

class BaiduTranslator:
    def __init__(self, appid, secret_key):
        self.appid = appid
        self.secret_key = secret_key
        self.url = "https://fanyi-api.baidu.com/api/trans/vip/translate"

    def translate(self, text, from_lang='en', to_lang='zh'):
        if not text:
            return ""
        # 百度 API 限制，这里简单处理下长度
        text = text[:2000]
        salt = str(random.randint(32768, 65536))
        sign_str = self.appid + text + salt + self.secret_key
        sign = hashlib.md5(sign_str.encode('utf-8')).hexdigest()
        
        params = {
            'q': text,
            'from': from_lang,
            'to': to_lang,
            'appid': self.appid,
            'salt': salt,
            'sign': sign
        }
        
        try:
            response = requests.get(self.url, params=params, timeout=10)
            result = response.json()
            if 'trans_result' in result:
                return "\n".join([item['dst'] for item in result['trans_result']])
            else:
                return text
        except Exception as e:
            print(f"Translation exception: {e}")
            return text

class AIAggregator:
    def __init__(self, translator):
        self.translator = translator
        self.en_sources = [
            {"name": "Hugging Face Blog", "url": "https://huggingface.co/blog/feed.xml", "type": "rss", "priority": 1},
            {"name": "arXiv AI/ML", "url": "http://export.arxiv.org/api/query?search_query=cat:cs.AI+OR+cat:cs.LG&sortOrder=descending&max_results=15", "type": "arxiv", "priority": 2},
            {"name": "OpenAI News", "url": "https://openai.com/news/rss.xml", "type": "rss", "priority": 3},
            {"name": "Reddit MachineLearning", "url": "https://www.reddit.com/r/MachineLearning/.rss", "type": "rss", "priority": 1},
            {"name": "Towards Data Science", "url": "https://towardsdatascience.com/feed", "type": "rss", "priority": 3}
        ]
        self.zh_sources = [
            {"name": "36氪 AI", "url": "https://36kr.com/feed", "type": "rss", "priority": 3},
            {"name": "V2EX AI", "url": "https://www.v2ex.com/feed/ai.xml", "type": "rss", "priority": 1},
            {"name": "机器之心", "url": "https://rsshub.app/wechat/wasi/5b575dd058e5c4583338dbd3", "type": "rss", "priority": 1}
        ]

    def fetch_rss(self, source, limit=5):
        news_list = []
        try:
            feed = feedparser.parse(source['url'])
            now = datetime.utcnow()
            for entry in feed.entries[:limit]:
                published_time = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    published_time = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    published_time = datetime(*entry.updated_parsed[:6])
                
                # 宽松一点，取最近 48 小时，防止时差漏掉
                if published_time and (now - published_time) > timedelta(hours=48):
                    continue

                news_list.append({
                    "title": entry.title,
                    "link": entry.link,
                    "summary": entry.get('summary', entry.get('description', '')),
                    "source": source['name'],
                    "priority": source['priority'],
                    "lang": "en" if any(source['url'] == s['url'] for s in self.en_sources) else "zh"
                })
        except Exception as e:
            print(f"Error fetching {source['name']}: {e}")
        return news_list

    def fetch_arxiv(self, source):
        news_list = []
        try:
            response = requests.get(source['url'], timeout=15)
            feed = feedparser.parse(response.content)
            for entry in feed.entries:
                news_list.append({
                    "title": entry.title,
                    "link": entry.link,
                    "summary": entry.summary,
                    "source": source['name'],
                    "priority": source['priority'],
                    "lang": "en"
                })
        except Exception as e:
            print(f"Error fetching arXiv: {e}")
        return news_list

    def process_all(self):
        all_news = []
        for src in self.en_sources:
            if src['type'] == 'rss':
                all_news.extend(self.fetch_rss(src))
            elif src['type'] == 'arxiv':
                all_news.extend(self.fetch_arxiv(src))
        
        for src in self.zh_sources:
            all_news.extend(self.fetch_rss(src))
        return all_news

def clean_html(text):
    if not text: return ""
    text = re.sub('<[^<]+?>', '', text)
    text = text.replace('&nbsp;', ' ').strip()
    return text

class NewsProcessor:
    def __init__(self, translator, webhook_url):
        self.translator = translator
        self.webhook_url = webhook_url

    def format_content(self, news_item):
        title = news_item['title']
        summary = clean_html(news_item['summary'])[:600]
        
        if news_item['lang'] == 'en':
            zh_title = self.translator.translate(title)
            zh_summary = self.translator.translate(summary)
        else:
            zh_title = title
            zh_summary = summary

        # 构造符合要求的结构
        # 主体 + 核心动作 + 核心结果/亮点
        # 尝试从摘要中提取前两句作为核心
        sentences = re.split('[。！？.!?]', zh_summary)
        core_action = " ".join([s.strip() for s in sentences if s.strip()][:2])
        if len(core_action) < 50:
            core_action = zh_summary[:200]

        content = f"【{zh_title}】\n要点：{core_action}\n来源渠道：{news_item['source']}\n原文链接：{news_item['link']}"
        return content

    def push_to_feishu(self, content):
        data = {"msg_type": "text", "content": {"text": content}}
        try:
            r = requests.post(self.webhook_url, json=data, timeout=10)
            print(f"Push response: {r.status_code}")
        except Exception as e:
            print(f"Feishu push error: {e}")

def main():
    APPID = os.getenv("BAIDU_APPID", "20260202002551271")
    SECRET = os.getenv("BAIDU_SECRET", "ScfkS7_NqfZ8AeTQE8b1")
    WEBHOOK = os.getenv("FEISHU_WEBHOOK", "https://open.feishu.cn/open-apis/bot/v2/hook/2420a4cd-8c88-435c-b986-459d7a492b11")
    
    translator = BaiduTranslator(APPID, SECRET)
    aggregator = AIAggregator(translator)
    processor = NewsProcessor(translator, WEBHOOK)
    
    print("Fetching news...")
    news_list = aggregator.process_all()
    
    # 过滤掉没有标题或链接的
    news_list = [n for n in news_list if n['title'] and n['link']]
    
    # 优先级排序 (1最高)
    news_list.sort(key=lambda x: x['priority'])
    
    # 限制10条
    selected_news = news_list[:10]
    
    if not selected_news:
        processor.push_to_feishu("今日无新增热点")
        return

    final_report = "📅 AI 每日资讯热点推送 (UTC 08:00)\n" + "="*20 + "\n\n"
    for i, item in enumerate(selected_news):
        formatted = processor.format_content(item)
        final_report += f"{i+1}. {formatted}\n\n"
    
    print(f"Pushing {len(selected_news)} news to Feishu...")
    processor.push_to_feishu(final_report)
    print("Done.")

if __name__ == "__main__":
    main()
