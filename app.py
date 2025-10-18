from flask import Flask, request, render_template, jsonify
import pandas as pd
import google.generativeai as genai
import os
import sqlite3
import re
from dotenv import load_dotenv
from langchain.llms import GoogleGenerativeAI
from langchain.utilities import SQLDatabase
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain.chains import create_sql_query_chain
from langchain.callbacks import get_openai_callback

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

# Configure the Gemini API with the key from environment variables
gemini_api_key = os.getenv('GEMINI_API_KEY')
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY not found in environment variables")

# Configure direct Gemini API
genai.configure(api_key=gemini_api_key)
model = genai.GenerativeModel('gemini-pro')

# Configure Langchain with Gemini
llm = GoogleGenerativeAI(model="gemini-pro", google_api_key=gemini_api_key)

def setup_sql_database(df, db_path=":memory:"):
    """Setup SQLite database and return connection and langchain db object"""
    conn = sqlite3.connect(db_path)
    df.to_sql('data', conn, index=False, if_exists='replace')
    db = SQLDatabase.from_uri(f"sqlite:///{db_path}")
    return conn, db

def create_langchain_sql_chain(db):
    """Create a Langchain SQL query chain"""
    template = """Based on the table schema below, write a SQLite query to answer the question.
    If you get any errors, rewrite the query to fix the errors.

    {schema}

    Question: {question}
    
    Give me just the SQL query, nothing else.
    Make sure to handle NULL values and data type conversions appropriately.
    The query should be compatible with SQLite.
    """

    prompt = PromptTemplate(
        input_variables=["schema", "question"],
        template=template,
    )

    query_chain = create_sql_query_chain(llm, db, prompt=prompt)
    return query_chain

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'})
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'})
    if file:
        filename = file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Infer schema from CSV
        df = pd.read_csv(filepath)
        # Keep original column names for the schema
        schema = {col: str(dtype) for col, dtype in df.dtypes.items()}
        
        return jsonify({'schema': schema, 'filename': filename})

@app.route('/query', methods=['POST'])
def query():
    data = request.get_json()
    question = data.get('question')
    filename = data.get('filename')
    use_langchain = data.get('use_langchain', True)  # Default to using Langchain
    
    if not question or not filename:
        return jsonify({'error': 'Missing question or filename'})
        
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    try:
        df = pd.read_csv(filepath)
        
        if use_langchain:
            # Use Langchain approach
            conn, db = setup_sql_database(df)
            query_chain = create_langchain_sql_chain(db)
            
            # Execute the chain to get the SQL query
            sql_query = query_chain.invoke({
                "schema": db.get_table_info(),
                "question": question
            })
        else:
            # Use direct Gemini API approach
            schema = {col: str(dtype) for col, dtype in df.dtypes.items()}
            prompt = f"""
            Given the following table schema for the table named 'data':
            {schema}

            And the first 5 rows of the data:
            {df.head().to_string()}

            Generate a SQL query that answers the following question:
            "{question}"

            IMPORTANT: 
            - The table name is 'data'
            - Use double quotes for column names that contain spaces
            - Do not modify column names
            - Only return the SQL query, nothing else
            """
        
        # Generate SQL query using Gemini
        response = model.generate_content(prompt)
        
        # --- Clean and extract the SQL query from the model's response ---
        raw_query = response.text
        print(f"---- RAW MODEL RESPONSE ----\n{raw_query}\n--------------------------")
        
        # Use regex to find the content within ```sql or ```sqlite blocks
        sql_match = re.search(r"```(?:sql|sqlite)\n(.*?)\n```", raw_query, re.DOTALL)
        
        if sql_match:
            # Extract the query from the first capturing group
            sql_query = sql_match.group(1).strip()
            
            # Clean up the query: remove any remaining backticks
            sql_query = sql_query.replace('`', '')
            
            # Replace 'Animal' with 'data' only when it's used as a table name (after FROM or JOIN)
            sql_query = re.sub(r'\b(FROM|JOIN)\s+Animal\b', r'\1 data', sql_query, flags=re.IGNORECASE)
            
            # Replace double-quoted column names with properly escaped column names
            sql_query = re.sub(r'"([^"]+)"', r'[\1]', sql_query)
            
            # Clean up any remaining backticks
            sql_query = sql_query.replace('`', '')
            
            print(f"Cleaned SQL Query: {sql_query}")
        else:
            raise Exception("Could not extract SQL query from model response")

        # --- Execute the query ---
        # Create an in-memory SQLite database
        conn = sqlite3.connect(':memory:')
        
        # Clean column names for SQL compatibility (e.g., remove spaces)
        original_columns = df.columns
        df.columns = df.columns.str.replace(' ', '_').str.replace(r'[^a-zA-Z0-9_]', '', regex=True)
        
        # Load the dataframe into the SQLite database
        table_name = 'data'
        df.to_sql(table_name, conn, index=False, if_exists='replace')
        
        # Execute the generated query
        cursor = conn.cursor()
        cursor.execute(sql_query)
        query_result_rows = cursor.fetchall()
        
        # Get column names from cursor description
        column_names = [description[0] for description in cursor.description] if cursor.description else []

        # Close the connection
        conn.close()
        
        # Format result for JSON
        query_result_dicts = [dict(zip(column_names, row)) for row in query_result_rows]
        
        return jsonify({'query': sql_query, 'result': query_result_dicts})
    except Exception as e:
        return jsonify({'error': str(e)})

if __name__ == '__main__':
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
    app.run(debug=True)
