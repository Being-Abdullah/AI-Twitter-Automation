from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import os
import pytz
import random
import zipfile
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import json
from time import sleep
from bs4 import BeautifulSoup
import requests
from urllib.parse import urlparse
from urllib.parse import urljoin
from time import sleep
import csv
from dotenv import load_dotenv
import openai
load_dotenv() 
CSV_FILE = "tweet_list.csv"
openai.api_key=os.getenv("OPENAI_API_KEY")
PROXY_HOST = os.getenv("PROXY_HOST")
PROXY_PORT = os.getenv("PROXY_PORT")
PROXY_USER = os.getenv("PROXY_USER")
PROXY_PASS = os.getenv("PROXY_PASS")

def human_find_element(driver_arg, xpath):
    element = WebDriverWait(driver_arg, 3).until(
         EC.presence_of_element_located((By.XPATH, xpath)))
    return element 
def human_clicker_js(driver_arg, xpath):
    element = WebDriverWait(driver_arg, 3).until(
        EC.presence_of_element_located((By.XPATH, xpath)))
def human_typer(driver_arg, xpath, text: str):
    element = WebDriverWait(driver_arg, 3).until(
        EC.presence_of_element_located((By.XPATH, xpath)))
    for s in text:
        element.send_keys(s)
        sleep(random.uniform(0.3, 0.1))
def human_clicker_click(driver_arg, xpath):
    element = WebDriverWait(driver_arg, 10).until(
    EC.presence_of_element_located((By.XPATH, xpath)))
    element.click()
def is_article_in_csv(article_url):
    if not os.path.exists(CSV_FILE):
        return False  # CSV doesn't exist, so no duplicates yet
    
    with open(CSV_FILE, mode="r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        for row in reader:
            if article_url in row:
                return True  # Article URL already exists
    return False
def save_article_to_csv(article_url):
    with open(CSV_FILE, mode="a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([article_url])     
class Browser:

    def __init__(self):

       
        self.proxy_enabled = True
    def get_random_zone(self):

        timezones = pytz.all_timezones
        random_timezone = random.choice(timezones)

        return random_timezone

    def create_chromedriver(self,PROXY_HOST, PROXY_PORT, PROXY_USER, PROXY_PASS):
        
        timezone = self.get_random_zone()
        manifest_json = """
        {
        "version": "1.0.0",
        "manifest_version": 2,
        "name": "Chrome Proxy",
        "permissions": [
            "proxy",
            "tabs",
            "unlimitedStorage",
            "storage",
            "<all_urls>",
            "webRequest",
            "webRequestBlocking"
        ],
        "background": {
            "scripts": ["background.js"]
        },
        "minimum_chrome_version":"22.0.0"
        }
        """

        background_js = """
        var config = {
            mode: "fixed_servers",
            rules: {
            singleProxy: {
                scheme: "http",
                host: "%s",
                port: parseInt(%s)
            },
            bypassList: ["localhost"]
            }
        };

        chrome.proxy.settings.set({value: config, scope: "regular"}, function() {});

        function callbackFn(details) {
            return {
                authCredentials: {
                username: "%s",
                password: "%s"
                }
            };
        }

        chrome.webRequest.onAuthRequired.addListener(
                callbackFn,
                {urls: ["<all_urls>"]},
                ['blocking']
        );
        """ % (PROXY_HOST, PROXY_PORT, PROXY_USER, PROXY_PASS)

        
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument("start-maximized")
        if self.proxy_enabled:
            pluginfile = 'proxy_auth_plugin.zip'
            with zipfile.ZipFile(pluginfile, 'w') as zp:
                zp.writestr("manifest.json", manifest_json)
                zp.writestr("background.js", background_js)
            chrome_options.add_extension(pluginfile)
        
        service = Service()
        chrome_options.add_argument("--disable-popup-blocking")
        caps = DesiredCapabilities.CHROME
        current_dir = os.getcwd()
        user_data_dir = os.path.join(current_dir, "ChromeProfile")
        
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument(f'--user-data-dir={user_data_dir}')
        chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        
        driver = webdriver.Chrome(service=service,options=chrome_options)
        
        tz_params = {'timezoneId': timezone}
        driver.execute_cdp_cmd('Emulation.setTimezoneOverride', tz_params)
        return driver
def scrape_website(url):
    try:
        driver.get(url)
        parsed_url = urlparse(url)
        BASE_URL = f"{parsed_url.scheme}://{parsed_url.netloc}"  # Extract base URL

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # Check specific sections for links
        search_areas = [
            ("div", "section__content"),
            ("div", "content"),
            ("div", "home-main"),
            ("div", "inside_cover_content"),
            ("section", "aList cf_show_classic")
            
        ]

        article_links = []

        # Try finding links in these sections first
        for tag, class_name in search_areas:
            found_section = soup.find(tag, class_=class_name)
            if found_section:
                print(f"✅ Found <{tag} class='{class_name}'>, extracting links...")
                article_links = [a["href"] for a in found_section.find_all("a", href=True)]
                break  # Stop searching after finding a valid section

        # If no links found in specific sections, fall back to all <a> tags
        if not article_links:
            print("⚠ No specific section found. Extracting from all <a> tags...")
            all_links = soup.find_all("a", href=True)
            article_links = [
                a["href"] for a in all_links
                if "/politics/" in a["href"] or "/news/" in a["href"] or "/world/" in a["href"]
            ]

        if not article_links:
            print("❌ No valid article links found.")
            return None  # Exit if no valid articles

        # Prevent infinite loop if all links exist in CSV
        tried_links = set()

        while True:
            if len(tried_links) == len(article_links):
                print("❌ All articles have already been processed. Exiting.")
                return None  # Stop if all links are in CSV

            random_article = random.choice(article_links)

            # Ensure the URL is absolute
            if not random_article.startswith("http"):
                random_article = urljoin(BASE_URL, random_article)

            # Check if the article is already processed
            if not is_article_in_csv(random_article):
                print(f"✅ Selected Article URL: {random_article}")
                return random_article

            tried_links.add(random_article)  # Track tried links

    except Exception as e:
        print(f"❌ Error fetching website: {e}")
        return None
def scrape_article(url):
    try:
        print("\n🔹 Starting to scrape:", url)
        
        # Open the article in Selenium
        driver.get(url)
        sleep(3)  # Allow JavaScript to load
        
        # Stop page loading manually to speed up scraping
        driver.execute_script("window.stop();")
        print("✅ Page loading stopped.")

        # Parse the page source with BeautifulSoup
        soup = BeautifulSoup(driver.page_source, "html.parser")
        parsed_url = urlparse(url)
        BASE_URL = f"{parsed_url.scheme}://{parsed_url.netloc}"

        # Extract article text from paragraphs
        paragraphs = soup.find_all("p")
        article_text = "\n".join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])

        # Define image XPaths (priority order)
        image_xpaths = [
            "//div[@class='image-ct inline']//img",
            "//div[@class='artImageContainer']//img",
            "//div[@class='dynamic-entry-content']//img",
            "//figure//img",
            "//article//img"
        ]

        # 1️⃣ Try finding an image using XPaths with Selenium
        image_url = None
        for xpath in image_xpaths:
            print(f"🔍 Searching for image using XPath: {xpath}")
            try:
                img_element = driver.find_element(By.XPATH, xpath)
                image_url = img_element.get_attribute("src")
                if image_url:
                    print(f"✅ Found image using XPath: {xpath} → {image_url}")
                    break  # Stop after finding the first valid image
            except Exception:
                continue  # Try the next XPath if not found

        # 2️⃣ If no image found using XPath, fall back to BeautifulSoup
        if not image_url:
            img_tags = soup.find_all("img")
            print(f"✅ Checking {len(img_tags)} <img> tags in HTML.")

            for img in img_tags:
                img_src = img.get("src")
                if img_src and ("news" in img_src or "featured" in img_src or "article" in img_src):
                    image_url = img_src
                    print(f"✅ Found fallback image: {image_url}")
                    break  # Stop after the first good image

        # 3️⃣ Convert relative URLs to absolute
        if image_url and not image_url.startswith("http"):
            image_url = urljoin(BASE_URL, image_url)

        return article_text[:4000], image_url, None

    except Exception as e:
        print(f"❌ Error scraping article: {e}")
        return None, None, f"❌ Error: {e}"



def download_image(image_url, folder, filename):
    try:
        # Create folder if it doesn't exist
        if not os.path.exists(folder):
            os.makedirs(folder)

        filepath = os.path.join(folder, filename)

        response = requests.get(image_url, stream=True)
        response.raise_for_status()

        # Save image locally in the specified folder
        with open(filepath, "wb") as file:
            for chunk in response.iter_content(1024):
                file.write(chunk)

        print(f"✅ Image successfully downloaded: {filepath}")
        return filepath
    except Exception as e:
        return f"Error downloading image: {e}"
def generate_tweet(article_text, image_url, length=50, style="engaging", num_variations=3, hashtags=True, thread=False):
    """
    Generates a tweet for a given topic with specific length and style.
    
    Parameters:
    - topic (str): The subject of the tweet.
    - length (int): Approximate word count.
    - style (str): Writing style (e.g., 'funny', 'emotional', 'informative').
    - Don't include any hashtag

    Returns:
    - List of generated tweets with proper \n formatting.
    """

    
    # prompt = f"""Write {num_variations} engaging tweets based on the following news article:
    prompt = f"""Write {num_variations} engaging tweets based on the following news article:

    {article_text}
    
    ### Clearly follow the Content Guidelines:
    - Use clear, impactful language with a natural Twitter tone.
    - Keep each tweet under {length} words.
    - Do not include any hashtags or emojis.
    - Ensure tweets use `\n` for proper line spacing.
    - Make the tweets engaging and conversational, but avoid unnecessary complexity.
    - Ensure tweets sound like natural social media posts, not summaries.
    - Format tweets properly using newlines \n to separate sentences clearly.
    
    ### Example Tweets (Use \n for new lines):
    1️. Big moves in Washington! \nThe latest policy shift is raising eyebrows.\n
    
    2️. Breaking: {image_url}\nMajor decision made today that could impact millions.\n
    
    3️. Congress just made a surprise announcement.\nWill it change everything?\n
    """


    
    
    print(prompt)
    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a social media content writer creating highly engaging Twitter posts."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.9,
        max_tokens=length * 4,
        n=num_variations
    )

    return [choice.message.content for choice in response.choices]



browser = Browser()
driver = browser.create_chromedriver(PROXY_HOST, PROXY_PORT, PROXY_USER, PROXY_PASS)
sleep(4)
driver.get('https://x.com/?lang=en')
sleep(3)
try:
    human_find_element(driver,"//span[contains(text(),'Happening now')]")
    print("LOGIN REQUIRED")
    print("START PROCESSING LOGIN")
    human_clicker_js(driver,"//span[contains(text(),'Sign in')]")
    human_clicker_click(driver,"//span[contains(text(),'Sign in')]")
    user_name = os.getenv("X_USER")
    user_password = os.getenv("X_PASS")
    human_typer(driver,'//input[@autocomplete="username"]',user_name)
    human_clicker_click(driver,"//span[contains(text(),'Next')]/ancestor::button")
    human_typer(driver,'//input[@autocomplete="current-password"]',user_password)
    human_clicker_click(driver,"//span[contains(text(),'Log')]/ancestor::button")
except:
    ()

driver.execute_script("window.open('');")  # Opens a new empty tab
sleep(2)

# Switch to the new tab
driver.switch_to.window(driver.window_handles[1])

# Open a new URL in the new tab (example: Google)
# driver.get("https://www.google.com")
sleep(3)
links = [
    "https://www.wnd.com/",
    "https://www.foxnews.com/politics/",
    "https://www.newsmax.com/politics/",
    "https://www.breitbart.com/politics/",
    "https://nypost.com/politics/"
]

random_link = random.choice(links)
# random_link
while True:
    article_url = scrape_website(random_link)
    
    if article_url:
        print("\n🔹 **Random Article URL:**", article_url)
    
        # Step 2: Scrape article text and image
        article_text, image_url, error = scrape_article(article_url)
        if article_text:
            save_article_to_csv(article_url)  # Save the new article to CSV
            break
tweets = generate_tweet(article_text, image_url, length=40, style="political", num_variations=1, hashtags=True, thread=False)


for idx, tweet in enumerate(tweets, 1):
    print(f"Tweet {idx}: {tweet}")
    image_tweet = tweet  
driver.switch_to.window(driver.window_handles[0])
human_typer(driver,'//div[@data-contents="true"]',image_tweet)

if image_url:
    downloaded_image = download_image(image_url,folder="wb", filename="tweet_image.jpg")
    IMAGE_PATH = os.path.abspath(os.path.join(os.getcwd(), "wb", "tweet_image.jpg"))

    # Upload the image in Selenium
    file_input = driver.find_element(By.XPATH, '//input[@type="file"]')
    file_input.send_keys(IMAGE_PATH)  # Send the correct absolute path
    sleep(2)
    
human_clicker_click(driver,"//button[@role='button']//span[text()='Post']")   
sleep(7)
driver.quit()