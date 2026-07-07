import os
import re
from flask import Flask, render_template, request, Response
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain_classic.chains.combine_documents import create_stuff_documents_chain

load_dotenv()

def rigorous_clean_text(text):
    """
    Cleans up broken spacing, rogue markdown remnants, and smashed words
    extracted from tight PDF formats.
    """
    text = re.sub(r'\*+', '', text)
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    text = re.sub(r'([a-zA-Z])([0-9])', r'\1 \2', text)
    text = re.sub(r'([0-9])([a-zA-Z])', r'\1 \2', text)
    text = re.sub(r'\.([a-zA-Z])', r'. \1', text)
    text = re.sub(r',([a-zA-Z0-9])', r', \1', text)
    text = re.sub(r':([a-zA-Z0-9])', r': \1', text)
    text = re.sub(r'\s+([.,;:?])', r'\1', text)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[:.]{2,}', ':', text)
    text = re.sub(r'\.{2,}', '.', text)
    
    return text.strip()

app = Flask(__name__)
UPLOAD_FOLDER = '/tmp'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash", 
    temperature=0.3,
    max_retries=5
)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/summarize', methods=['POST'])
def summarize():
    if 'file' not in request.files:
        return "No file part", 400
    file = request.files['file']
    if file.filename == '':
        return "No selected file", 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    loader = PyPDFLoader(filepath)
    docs = loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=3000, chunk_overlap=300)
    split_docs = text_splitter.split_documents(docs)

    #Clean up file after parsinh
    if os.path.exists(filepath):
        os.remove(filepath)

    def generate():
        yield "data: [STATUS] Optimizing and preparing document chunks...\n\n"
        #summarize chunks
        map_template = "Summarize the key takeaways of this section concisely:\n\n{context}"
        map_prompt = PromptTemplate.from_template(map_template)
        map_chain = create_stuff_documents_chain(llm, map_prompt)
        
        yield f"data: [STATUS] Processing {len(split_docs)} chunks via parallel maps...\n\n"
        
        map_inputs = [{"context": [doc]} for doc in split_docs]
        map_results = map_chain.batch(map_inputs, config={"max_concurrency": 3})
        
        yield "data: [STATUS] Synthesizing final overview...\n\n"
        
        #Reduce Step
        reduce_template = (
            "You are an expert analyst. Collate and synthesize the following sections into a "
            "comprehensive, cohesive report using clear paragraphs and bullet points. "
            "Ensure proper spacing between words:\n\n{context}"
        )
        reduce_prompt = PromptTemplate.from_template(reduce_template)
        
        #Cleaning map summaries
        cleaned_map_results = [rigorous_clean_text(result) for result in map_results]
        combined_context = "\n\n".join(cleaned_map_results)
        formatted_prompt = reduce_prompt.format(context=combined_context)
        
        #Stream the raw tokens directly to the user
        for chunk in llm.stream(formatted_prompt):
            if chunk.content:
                yield f"data: {chunk.content}\n\n"
            
    return Response(generate(), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(debug=True, port=5000)