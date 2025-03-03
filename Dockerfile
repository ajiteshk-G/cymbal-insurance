FROM python:3.12

RUN mkdir app
WORKDIR /app

# Install dependencies
COPY requirements.txt .
#RUN apt-get update
#RUN apt-get install libc6-dev 
#RUN apt-get install build-essential
RUN pip install --no-cache-dir -r requirements.txt

# Set environment variables for authentication (replace with your actual path)
# ENV GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/llm-project-52521-798974421649.json"

# Copy the application code
COPY . .

# Expose the Streamlit port
EXPOSE 8501 

# Run the Streamlit app
CMD ["streamlit", "run", "Future Of Medical Insurance.py","--server.enableCORS=false", "--server.enableXsrfProtection=false"]
