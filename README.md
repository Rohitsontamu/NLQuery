# Natural Language to SQL Query Generator

This project is a web application that converts natural language questions into SQL queries. It uses a Flask backend and a simple HTML/JavaScript frontend.

## Features

-   Upload a CSV file to be used as the database table.
-   The application infers the table schema from the CSV.
-   Ask a question in natural language.
-   The application uses a Hugging Face transformer model to generate a SQL-like query.

## Project Structure

-   `app.py`: The main Flask application.
-   `templates/index.html`: The frontend of the application.
-   `static/`: Contains CSS and JavaScript files.
-   `uploads/`: Directory where uploaded CSV files are stored.
-   `requirements.txt`: A list of Python dependencies.

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd <repository-name>
    ```

2.  **Create a virtual environment and activate it:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
    ```

3.  **Install the dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the application:**
    ```bash
    python app.py
    ```

5.  Open your browser and go to `http://127.0.0.1:5000`.

## How to Use

1.  **Upload a CSV file:** Click on "Choose File" and select a CSV file from your computer. Then click "Upload". The application will display the schema of the table.
2.  **Ask a question:** Type a question about the data in the CSV file in the text box (e.g., "What is the average age?").
3.  **Generate Query:** Click on "Generate Query". The application will display the generated SQL-like query.
