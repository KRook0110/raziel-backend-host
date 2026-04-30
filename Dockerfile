# Use a slim version of Python to keep the image small
FROM python:3.13-slim

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file first to leverage Docker cache
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of your application code
COPY . .

# Expose the port your app runs on (usually 8080 for Cloud Run)
EXPOSE 8080

# Command to run the application
# Using 0.0.0.0 is critical so the container can accept outside traffic
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
