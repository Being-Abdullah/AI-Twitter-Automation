#  Autonomous News-to-X (Twitter) AI Agent

An end-to-end automation pipeline that monitors news outlets, uses LLMs (GPT-4o) to generate engaging social media content, and automates the posting process using Selenium.

##  Key Features
- **Smart Web Scraping:** Dynamically extracts political news and featured images from multiple sources (Fox News, Breitbart, Newsmax, etc.).
- **AI-Powered Synthesis:** Integrated with OpenAI's GPT-4o to transform dry articles into high-engagement tweets.
- **Advanced Browser Automation:** - Bypasses bot detection using custom Chrome profiles and CDP commands.
    - Implements human-like typing speeds and randomized delays.
    - Automated proxy authentication via dynamically generated Chrome extensions.
- **State Management:** Uses a local database (CSV) to prevent duplicate posts.

## 🛠 Tech Stack
- **Language:** Python 3.x
- **Automation:** Selenium WebDriver
- **AI:** OpenAI API (GPT-4o)
- **Parsing:** BeautifulSoup4
- **Network:** Requests, Urllib

## 🏗 How It Works
1. **Targeting:** The script selects a random reputable news source.
2. **Extraction:** It scrapes the article text and identifies the primary image URL.
3. **Generation:** GPT-4o generates 3 variations of a tweet based on the content.
4. **Execution:** Selenium logs into X.com, uploads the media, types the content, and posts.