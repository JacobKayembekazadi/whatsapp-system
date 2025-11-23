# WhatsApp Outbound System

FastAPI-based WhatsApp outbound messaging system with Google AI SDK integration for lead classification.

## Prerequisites

- Python 3.10 or higher
- Google API key (for Gemini AI)
- Airtable account and base
- WhatsApp Business API access (Meta or Twilio)

## Installation

1. Clone the repository or navigate to the project directory

2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy environment template:
   ```bash
   cp .env.example .env
   ```

5. Edit `.env` file and add your API keys (see Configuration section below)

## Configuration

### Required API Keys

1. **Google AI SDK**: 
   - Get from: https://makersuite.google.com/app/apikey
   - Add to `.env` as `GOOGLE_API_KEY`

2. **Airtable**: 
   - Personal Access Token: https://airtable.com/create/tokens
   - Base ID: Found in your Airtable URL (`https://airtable.com/appXXXXXXXXXXXXXX`)
   - Add to `.env` as `AIRTABLE_API_KEY` and `AIRTABLE_BASE_ID`

3. **WhatsApp**: Choose either Meta or Twilio
   - **Meta**: https://developers.facebook.com/apps/
     - Add `META_ACCESS_TOKEN` and `META_PHONE_NUMBER_ID` to `.env`
   - **Twilio**: https://console.twilio.com/
     - Add `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_WHATSAPP_NUMBER` to `.env`

### Airtable Setup

Create an Airtable base with the following tables:
- Users
- Agencies
- Campaigns
- Contacts
- Scripts
- OptOuts
- ActivityLog

See the `n8n-workflows/AIRTABLE_COMPLETE_SCHEMA.md` file for complete schema details.

## Running the Application

### Development Mode

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the run script:
```bash
python run.py
```

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check
- `POST /api/classify` - Classify a lead (Phase 3)

## Testing

Run tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=app
```

## Project Structure

```
app/
├── api/          # API endpoints
├── services/     # Business logic
├── schedulers/   # Background tasks
├── models/       # Data models
└── utils/        # Utilities
```

## Development

Format code:
```bash
black app/
```

Type checking:
```bash
mypy app/
```

Linting:
```bash
flake8 app/
```

## License

[Your License]

