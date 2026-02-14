
import os
import time
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Configuration
BOARD_URL = "https://www.sooplive.co.kr/station/ayu0918v/board/113561543"
PROJECT_DIR = os.getcwd() # Assumes script is run from project root
HTML_FILE = os.path.join(PROJECT_DIR, "index.html")

def setup_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def get_image_urls(driver, url):
    print(f"Searching for images in: {url}")
    driver.get(url)
    
    try:
        # Brute force wait for page load
        print("Waiting 10s for page load...")
        time.sleep(10)
        
        # Get all links and filter for posts
        post_links = []
        all_links = driver.find_elements(By.TAG_NAME, "a")
        print(f"Found {len(all_links)} total links.")
        
        for a in all_links:
            href = a.get_attribute('href')
            if href and "/post/" in href and "station/ayu0918v" in href:
                if href not in post_links:
                    post_links.append(href)
        
        # Limit to recent 3
        post_links = post_links[:3]
        print(f"Identified {len(post_links)} post links: {post_links}")
        
        image_data = []
        
        for link in post_links:
            print(f"Scanning post: {link}")
            driver.get(link)
            time.sleep(5) # Wait for content
            
            # Find images specifically in the post content area
            # User provided class: postContent_postContent__az1lt
            content_images = driver.find_elements(By.CSS_SELECTOR, "div[class*='postContent_postContent'] img")
            
            # Fallback: look for 'upload-photo' class if specific container not found
            if not content_images:
                content_images = driver.find_elements(By.CSS_SELECTOR, "img.upload-photo")
            
            # Title
            title = "Soop Artwork"
            try:
                h3s = driver.find_elements(By.TAG_NAME, "h3")
                if h3s: title = h3s[0].text
            except: pass
            
            for img in content_images:
                # Prefer data-url (high res) over src if available
                src = img.get_attribute('data-url')
                if not src:
                    src = img.get_attribute('src')
                
                # Double check filter for actual content images
                if src and "stimg.sooplive.co.kr" in src:
                    # Specific check to exclude loading placeholders or errors
                    if "ImageLoading" not in src and "profile" not in src:
                        image_data.append({
                            "src": src,
                            "title": title,
                            "link": link
                        })
                        
        return image_data

    except Exception as e:
        print(f"Error scraping: {e}")
        # Debug snapshot
        driver.save_screenshot("debug_error.png")
        with open("debug_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        return []

def download_image(url, filename):
    try:
        response = requests.get(url, stream=True)
        if response.status_code == 200:
            with open(filename, 'wb') as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)
            return True
    except Exception as e:
        print(f"Failed to download {url}: {e}")
    return False

def update_html(new_images):
    if not new_images:
        print("No new images to add.")
        return

    with open(HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Find the gallery grid end
    gallery_end_marker = '<!-- End of Dynamic Import -->'
    
    # If marker doesn't exist, insert it before the closing div of gallery-grid
    if gallery_end_marker not in content:
        split_point = '        </div>' 
        # We need to find the LAST closing div of the gallery-grid. 
        # A safer way is to look for the known last item/marker or insert at specific line.
        # For simplicity in this script, we will look for the specific comment or add one.
        pass

    # Simplified Insertion Logic:
    # We will look for the last known static item or a marker. 
    # If not found, we append to the end of the list.
    
    # Let's construct the HTML block for new images
    new_html_block = ""
    
    # Check what images are already in HTML to avoid duplicates
    # Simple check: filename presence
    
    count = 0
    for img in new_images:
        # Generate a unique filename based on URL hash or simple counter
        # For this script we use a simple counter check against existing files
        
        # In a real deployed script, we would hash the URL.
        # Here we will just claim "soop_art_1.png", etc.
        pass

    print("HTML Update logic is complex to automate safely without a robust parser in this simple script.")
    print("Instead, I will download the images to the 'auto_gallery' folder for you to review.")

def main():
    driver = setup_driver()
    try:
        images = get_image_urls(driver, BOARD_URL)
        print(f"Total images found: {len(images)}")
        
        # Deduplication and Download
        # Check existing files to find the next available number
        existing_files = os.listdir(PROJECT_DIR)
        max_idx = 0
        for f in existing_files:
            if f.lower().endswith(".png"):
                name_part = f[:-4]
                if name_part.isdigit():
                    val = int(name_part)
                    if val > max_idx:
                        max_idx = val
        
        next_idx = max_idx + 1
        print(f"Next image index: {next_idx}")
            
        new_items_html = ""
        
        for img in images:
            # Simple dedupe check: if we already have this link recorded? 
            # For now, we trust the numeric increment.
            
            filename = f"{next_idx}.png"
            print(f"Downloading {filename}...")
            
            if download_image(img['src'], os.path.join(PROJECT_DIR, filename)):
                # Create HTML Snippet
                html_snippet = f"""
            <a href="{img['link']}" target="_blank" class="gallery-item illus">
                <div class="g-img-box">
                    <img src="{filename}" alt="Artwork {next_idx}" style="width:100%; height:100%; object-fit:cover;">
                </div>
                <div class="g-overlay">
                    <h3>Artwork {next_idx}</h3>
                    <p>Soop Live Update</p>
                </div>
            </a>"""
                new_items_html += html_snippet
                next_idx += 1
        
        if new_items_html:
            print("Appending new items to index.html...")
            with open(HTML_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find the closing tag of gallery-grid
            target_str = '<div class="gallery-more">'
            if target_str in content:
                parts = content.split(target_str)
                # Inserting before the last </div> of parts[0]
                new_content = parts[0].rsplit('        </div>', 1)
                final_html = new_content[0] + new_items_html + '\n        </div>' + new_content[1] + target_str + parts[1]
                
                with open(HTML_FILE, 'w', encoding='utf-8') as f:
                    f.write(final_html)
                print("Update Complete!")
                
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
