// Update UI
document.getElementById('fileInput').addEventListener('change', function(e) {
    if(e.target.files[0]) {
        document.getElementById('uploadText').innerText = `Selected: ${e.target.files[0].name}`;
    }
});

document.getElementById('uploadForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('fileInput');
    if (!fileInput.files[0]) {
        alert("Please select a PDF file first!");
        return;
    }

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    const statusDiv = document.getElementById('status');
    const outputDiv = document.getElementById('output');
    const submitBtn = document.getElementById('submitBtn');

    // Reset UI
    statusDiv.innerText = "Uploading file...";
    statusDiv.style.display = "block";
    outputDiv.innerText = "";
    outputDiv.style.display = "none";
    submitBtn.disabled = true;

    try {
        // Post to flask
        const response = await fetch('/summarize', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error("Failed to start summarization pipeline");

        // 3. Initialize the Stream Reader
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        outputDiv.style.display = "block";
        let lastChunkEndedWithSpace = true;

        // Continuous stream reading
        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value, { stream: true });
            const lines = chunk.split('\n');
            
            for (let line of lines) {
                if (line.startsWith('data: ')) {
                    const content = line.replace('data: ', '').trimEnd();
                    
                    // Skip empty data
                    if (!content) continue;

                    if (content.startsWith('[STATUS]')) {
                        statusDiv.innerText = content.replace('[STATUS] ', '');
                    } else {
                        if (!lastChunkEndedWithSpace && !content.startsWith(' ') && !content.startsWith('.')) {
                            outputDiv.innerText += " ";
                        }
                        
                        outputDiv.innerText += content;
                        lastChunkEndedWithSpace = content.endsWith(' ') || content.endsWith('\n');
                    }
                }
            }
        }
        
        // Final
        statusDiv.innerText = "Summary Complete!";

    } catch (error) {
        statusDiv.innerText = `Error: ${error.message}`;
    } finally {
        submitBtn.disabled = false;
    }
});