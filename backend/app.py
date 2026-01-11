from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import wikipedia
import requests
import google.generativeai as genai 
from io import BytesIO
import time
import random

# --- CHARTING LIBRARIES ---
import matplotlib
matplotlib.use('Agg') # Required for servers to prevent GUI errors
import matplotlib.pyplot as plt

app = Flask(__name__)
CORS(app)

# --- 1. CONFIGURATION ---
GENAI_API_KEY = "AIzaSyBxz1DmbZ7-8GPlzwFeYG2wBq81W9pkD_A"
genai.configure(api_key=GENAI_API_KEY)
model = genai.GenerativeModel('gemini-flash-latest') 

# --- THEME ENGINE ---
def apply_theme(slide, theme_name):
    bg_color = RGBColor(255, 255, 255) 
    text_color = RGBColor(0, 0, 0)

    if theme_name == "Dark":
        bg_color = RGBColor(30, 30, 30)
        text_color = RGBColor(220, 220, 220)
    elif theme_name == "Blue":
        bg_color = RGBColor(0, 51, 102)
        text_color = RGBColor(255, 255, 255)
    elif theme_name == "Orange":
        bg_color = RGBColor(255, 245, 230)
        text_color = RGBColor(100, 50, 0)

    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = bg_color
    return text_color

# --- AI CONTENT GENERATOR ---
def get_ai_content(topic, section):
    prompt = f"Write 3 short, punchy bullet points for a presentation slide about '{section}' regarding '{topic}'. Keep it under 50 words total. Do not use asterisks."
    
    for attempt in range(1, 4):
        try:
            print(f"    Asking Gemini (Attempt {attempt})...")
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            err_msg = str(e)
            print(f"    Gemini Error: {err_msg}")
            if "429" in err_msg:
                print("    Rate Limit Hit. Waiting 5 seconds...")
                time.sleep(5)
            else:
                return f"Error: {err_msg}"
    return "Could not generate text. (Rate Limit Exceeded)"

# --- IMAGE FINDER ---
def get_image_url(search_query):
    try:
        wikipedia.set_lang("en")
        search_results = wikipedia.search(search_query)
        if len(search_results) > 0:
            page = wikipedia.page(search_results[0], auto_suggest=False)
            images = [img for img in page.images if img.lower().endswith(('.jpg', '.png'))]
            junk = ['svg', 'logo', 'icon', 'map', 'chart']
            clean_images = [img for img in images if not any(bad in img.lower() for bad in junk)]
            if clean_images: return clean_images[0]
    except:
        pass
    return None

# --- CHART GENERATOR (NEW!) ---
def create_chart_image(topic, theme_name):
    # 1. Create fake but realistic data
    years = ['2020', '2021', '2022', '2023', '2024']
    values = [random.randint(10, 50) for _ in range(5)]
    # Make the data trend upwards so it looks positive
    values.sort() 
    
    # 2. Setup colors based on theme
    plt.figure(figsize=(5, 4))
    if theme_name == 'Dark':
        plt.style.use('dark_background')
        bar_color = '#4CAF50' # Green
    else:
        plt.style.use('default')
        bar_color = '#1976D2' # Blue

    # 3. Draw the Plot
    plt.bar(years, values, color=bar_color)
    plt.title(f"Growth Trend: {topic}")
    plt.xlabel("Year")
    plt.ylabel("Impact / Value")
    
    # 4. Save to Memory (not disk)
    img_buffer = BytesIO()
    plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=100)
    img_buffer.seek(0)
    plt.close() # Close plot to free memory
    return img_buffer

# --- SLIDE BUILDER (Standard) ---
def create_slide(prs, title_text, topic, section_name, theme_name):
    print(f"--> Generating slide: {title_text}")
    ai_text = get_ai_content(topic, section_name)
    image_url = get_image_url(topic + " " + section_name)

    slide = prs.slides.add_slide(prs.slide_layouts[6]) 
    text_color = apply_theme(slide, theme_name)

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(1))
    title_frame = title_box.text_frame
    title_frame.text = title_text
    p = title_frame.paragraphs[0]
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = text_color
    p.alignment = PP_ALIGN.CENTER

    # Content
    content_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.0), Inches(5.0), Inches(5))
    tf = content_box.text_frame
    tf.word_wrap = True
    tf.text = ai_text 
    for paragraph in tf.paragraphs:
        paragraph.font.size = Pt(20)
        paragraph.font.color.rgb = text_color
        paragraph.alignment = PP_ALIGN.LEFT

    # Image
    if image_url:
        try:
            response = requests.get(image_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=5)
            if response.status_code == 200:
                slide.shapes.add_picture(BytesIO(response.content), Inches(6.0), Inches(2.0), width=Inches(3.5))
        except:
            pass
    time.sleep(2) 

# --- CHART SLIDE BUILDER (NEW!) ---
def create_chart_slide(prs, topic, theme_name):
    print(f"--> Generating Chart Slide for {topic}")
    
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    text_color = apply_theme(slide, theme_name)

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(1))
    tf = title_box.text_frame
    tf.text = "Market Analysis"
    tf.paragraphs[0].font.size = Pt(40)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = text_color
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Generate Chart Image
    chart_img = create_chart_image(topic, theme_name)
    
    # Place Chart in Center
    slide.shapes.add_picture(chart_img, Inches(2.5), Inches(2.0), width=Inches(5.0))

@app.route('/generate_ppt', methods=['POST'])
def generate_ppt():
    data = request.get_json()
    topic = data.get('topic', 'Topic')
    count = data.get('slide_count', 3)
    theme = data.get('theme', 'Light')

    print(f"Gemini is researching {count} slides on '{topic}'...")
    
    prs = Presentation()
    create_slide(prs, topic.upper(), topic, "Introduction", theme)
    
    sections = ["History", "How it Works", "Benefits", "Challenges", "Future"]
    
    # Add regular slides
    for i in range(min(count - 2, len(sections))): # Reserve space for chart
        section = sections[i]
        create_slide(prs, f"{section} of {topic}", topic, section, theme)

    # Add the Chart Slide near the end
    create_chart_slide(prs, topic, theme)

    filename = f"{topic.replace(' ', '_')}_{theme}.pptx"
    prs.save(filename)
    return jsonify({"message": "Done", "file": filename})

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)