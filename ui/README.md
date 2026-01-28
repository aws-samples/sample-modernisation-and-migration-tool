# File Converter Application

A React application for converting code from one language to another using AI.

## Setup Instructions

### Backend Setup

1. Navigate to the API directory:
   ```
   cd assets/api
   ```

2. Install dependencies:
   ```
   npm install
   ```

3. Create a .env file:
   ```
   cp .env.example .env
   ```

4. Edit the .env file with your AWS credentials:
   ```
   AWS_REGION=us-east-1
   AWS_ACCESS_KEY_ID=your_access_key_id
   AWS_SECRET_ACCESS_KEY=your_secret_access_key
   ```

5. Start the backend server:
   ```
   npm start
   ```

### Frontend Setup

1. Navigate to the frontend directory:
   ```
   cd assets/streamlit
   ```

2. Install dependencies:
   ```
   npm install
   ```

3. Start the frontend development server:
   ```
   npm start
   ```

## Usage

1. Open your browser and go to http://localhost:3000
2. Use the File Converter interface to:
   - Upload or paste code
   - Specify input and output languages
   - Add optional instructions, examples, or templates
   - Generate converted code using AI

## Troubleshooting

If you see proxy errors, make sure:
1. The backend server is running at http://localhost:3001
2. Your AWS credentials are correctly set in the .env file
