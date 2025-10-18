document.addEventListener('DOMContentLoaded', () => {
    const uploadForm = document.getElementById('upload-form');
    const queryForm = document.getElementById('query-form');
    const schemaDisplay = document.getElementById('schema-display');
    const queryResult = document.getElementById('query-result');
    const resultTableContainer = document.getElementById('result-table');
    let currentFilename = '';

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(uploadForm);
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        const result = await response.json();
        if (result.error) {
            schemaDisplay.textContent = `Error: ${result.error}`;
        } else {
            currentFilename = result.filename;
            let schemaHtml = '<h3>Schema:</h3><ul>';
            for (const col in result.schema) {
                schemaHtml += `<li>${col}: ${result.schema[col]}</li>`;
            }
            schemaHtml += '</ul>';
            schemaDisplay.innerHTML = schemaHtml;
        }
    });

    queryForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const question = document.getElementById('question-input').value;
        if (!currentFilename) {
            queryResult.textContent = 'Please upload a file first.';
            return;
        }
        const response = await fetch('/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question: question, filename: currentFilename })
        });
        const result = await response.json();
        if (result.error) {
            queryResult.textContent = `Error: ${result.error}`;
            resultTableContainer.innerHTML = ''; // Clear previous results
        } else {
            queryResult.textContent = `Generated Query: ${result.query}`;
            
            // Display the result in a table
            if (result.result && result.result.length > 0) {
                let tableHtml = '<h3>Query Result:</h3><table border="1"><thead><tr>';
                const headers = Object.keys(result.result[0]);
                headers.forEach(header => {
                    tableHtml += `<th>${header}</th>`;
                });
                tableHtml += '</tr></thead><tbody>';
                
                result.result.forEach(row => {
                    tableHtml += '<tr>';
                    headers.forEach(header => {
                        tableHtml += `<td>${row[header]}</td>`;
                    });
                    tableHtml += '</tr>';
                });
                
                tableHtml += '</tbody></table>';
                resultTableContainer.innerHTML = tableHtml;
            } else if (result.result) {
                resultTableContainer.textContent = 'Query executed, but returned no results.';
            } else {
                 resultTableContainer.innerHTML = '';
            }
        }
    });
});
