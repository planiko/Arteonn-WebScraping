import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import re

def format_image_url(url):
    # Remove the resizing part from the URL
    url = re.sub(r'/v1/fit/w_500,h_500,q_90/file.jpg$', '', url)
    
    # Check if the URL is for a video thumbnail and convert it accordingly
    match = re.search(r'([0-9a-f]+)_f002\.jpg$', url)
    if match:
        video_id = match.group(1)
        return f'https://video.wixstatic.com/video/{video_id}/1080p/mp4/file.mp4'

    return url

def scrape_product(url):
    response = requests.get(url)
    if response.status_code != 200:
        return {
            'Link': url,
            'Title': 'not found',
            'Description': 'not found',
            'Variants': 'not found',
            'Images': 'not found'
        }
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Extract the title
    title_tag = soup.find('h1', {'data-hook': 'product-title'})
    title = title_tag.text.strip() if title_tag else 'not found'
    
    # Extract the description as HTML content
    description_tag = soup.find('pre', {'data-hook': 'description'})
    description = str(description_tag) if description_tag else 'not found'
    
    # Initialize variables
    variants_list = []
    images_list = []

    # Extract variants from the application/json script
    variants_script = soup.find('script', {'id': 'wix-warmup-data', 'type': 'application/json'})
    if variants_script:
        try:
            variants_data = json.loads(variants_script.string)
            # Navigate through the JSON structure to find the variants
            product_data = variants_data.get('appsWarmupData', {}).get('1380b703-ce81-ff05-f115-39571d94dfcd', {}).get('productPage_EUR_affiche-monsieur-malchance', {}).get('catalog', {}).get('product', {})
            if product_data:
                for option in product_data.get('options', []):
                    for selection in option.get('selections', []):
                        variant_title = selection.get('value', 'not found')
                        price = selection.get('linkedMediaItems', [{}])[0].get('price', 'not found')
                        status = 'in stock' if selection.get('visible', True) else 'out of stock'
                        variants_list.append(f"{variant_title}|{price}|{status}")

        except json.JSONDecodeError:
            variants_list = ['not found']

    # Extract images from the application/ld+json script
    images_script = soup.find('script', type='application/ld+json')
    if images_script:
        try:
            images_data = json.loads(images_script.string)
            images_list = [format_image_url(img['contentUrl']) for img in images_data.get('image', []) if 'contentUrl' in img]
        except json.JSONDecodeError:
            images_list = ['not found']

    variants = ','.join(variants_list) if variants_list else 'not found'
    images = '|'.join(images_list) if images_list else 'not found'

    return {
        'Link': url,
        'Title': title,
        'Description': description,
        'Variants': variants,
        'Images': images
    }

# Read the list of URLs from the CSV file
input_df = pd.read_csv('input.csv')
urls = input_df['Link'].tolist()

# Prepare the output data
output_data = []

# Scrape data for each URL
for url in urls:
    product_data = scrape_product(url)
    output_data.append(product_data)

# Create a DataFrame and save to CSV
output_df = pd.DataFrame(output_data)
output_df.to_csv('output.csv', index=False)

print('Scraping completed and data saved to output.csv.')
