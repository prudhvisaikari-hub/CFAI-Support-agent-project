# Customer Support Ticket Classification System

An AI-powered ticket classification and routing system for customer support teams with machine learning, web interface, and comprehensive API.

## 🌟 Features

- **AI Classification**: Automatic categorization (Account, Technical, Billing, Feature Request)
- **Priority Detection**: Intelligent priority assignment (High, Medium, Low)
- **Smart Routing**: Automatic team assignment based on category and priority
- **Web Interface**: Beautiful, responsive UI for ticket submission
- **REST API**: FastAPI-based API with automatic documentation
- **Database Storage**: SQLite database for ticket persistence
- **Performance Metrics**: Real-time tracking of processing time and throughput
- **Input Validation**: Comprehensive validation with Pydantic
- **Logging**: Structured logging for monitoring and debugging
- **Docker Support**: Containerized deployment with Docker and Docker Compose
- **Unit Tests**: Comprehensive test suite

## 📁 Project Structure

```
├── Train.py              # Model training script
├── tickets.csv           # Training data
├── category_model.pkl    # Trained category classifier
├── priority_model.pkl    # Trained priority classifier
├── routing.py            # Ticket routing logic
├── database.py           # Database operations
├── app.py               # Flask API server (simple)
├── main.py              # FastAPI server (advanced with metrics)
├── static/              # Web interface files
│   ├── index.html       # Main HTML page
│   ├── style.css        # Styling
│   └── script.js        # Frontend JavaScript
├── test_api.py          # Flask API tests
├── test_main.py         # FastAPI tests
├── test_unit.py         # Unit tests
├── requirements.txt     # Python dependencies
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose configuration
└── README.md            # This file
```

## Features

- **Category Classification**: Account, Technical, Billing, Feature Request
- **Priority Classification**: High, Medium, Low
- **Automatic Team Routing**: Routes tickets to appropriate teams based on category and priority
- **Performance Metrics**: Track processing time and throughput

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- pip

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd customer-support-ticket
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Train the models** (if not already trained)
```bash
python Train.py
```

4. **Run the server**
```bash
# Option 1: FastAPI (Recommended)
uvicorn main:app --reload

# Option 2: Flask (Simple)
python app.py
```

5. **Access the application**
- Web Interface: http://127.0.0.1:8000
- API Documentation: http://127.0.0.1:8000/docs
- Alternative API Documentation: http://127.0.0.1:8000/redoc

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)
```bash
docker-compose up -d
```

### Using Docker
```bash
# Build the image
docker build -t ticket-classifier .

# Run the container
docker run -p 8000:8000 ticket-classifier
```

## 📚 API Documentation

### Endpoints

#### FastAPI Server (Port 8000)

**GET /** - Web Interface
- Returns the main HTML interface

**POST /classify** - Classify Ticket
- Request Body:
```json
{
  "text": "My password is not working"
}
```
- Response:
```json
{
  "category": "Account",
  "priority": "High",
  "assigned_team": "Account Management - Priority Team",
  "confidence": {
    "category": 0.85,
    "priority": 0.92
  },
  "latency_ms": 12.34
}
```

**GET /metrics** - System Metrics
- Response:
```json
{
  "tickets_processed": 150,
  "avg_latency_ms": 15.67
}
```

#### Flask Server (Port 5000)

**GET /** - API Information

**GET /health** - Health Check

**POST /predict** - Classify Ticket
- Request Body:
```json
{
  "text": "My password is not working"
}
```

## 🧪 Testing

### Run Unit Tests
```bash
python test_unit.py
```

### Test Flask API
```bash
python test_api.py
```

### Test FastAPI
```bash
python test_main.py
```

### Test Coverage
The test suite includes:
- Routing logic tests
- Model prediction tests
- Input validation tests
- API endpoint tests

## Team Routing Rules

| Category | Priority | Assigned Team |
|----------|----------|---------------|
| Account | High | Account Management - Priority Team |
| Account | Medium/Low | Account Management - Standard Team |
| Technical | High | Technical Support - Emergency Team |
| Technical | Medium/Low | Technical Support - Standard Team |
| Billing | High | Billing Department - Priority Team |
| Billing | Medium/Low | Billing Department - Standard Team |
| Feature Request | High | Product Team - Priority Queue |
| Feature Request | Medium | Product Team - Standard Queue |
| Feature Request | Low | Product Team - Backlog |

## Response Format

### Flask Response
```json
{
  "ticket_text": "My password is not working",
  "predictions": {
    "category": "Account",
    "priority": "High"
  },
  "confidence": {
    "category": {...},
    "priority": {...}
  }
}
```

### FastAPI Response
```json
{
  "category": "Account",
  "priority": "High",
  "assigned_team": "Account Management - Priority Team",
  "confidence": {
    "category": 0.85,
    "priority": 0.92
  },
  "latency_ms": 12.34
}
## 🎯 Model Performance

The system uses scikit-learn's Logistic Regression with TF-IDF vectorization:

- **Category Classification**: Account, Technical, Billing, Feature Request
- **Priority Classification**: High, Medium, Low
- **Training Data**: 20 sample tickets (expandable)
- **Features**: TF-IDF text vectorization
- **Model**: Logistic Regression with default parameters

### Improving Accuracy

To improve model accuracy:
1. Add more training data to `tickets.csv`
2. Run `python Train.py` to retrain models
3. Consider using more advanced models (Random Forest, XGBoost, Neural Networks)
4. Implement cross-validation and hyperparameter tuning

## 🔧 Configuration

### Environment Variables
Create a `.env` file for configuration:
```env
LOG_LEVEL=INFO
DATABASE_PATH=tickets.db
API_HOST=0.0.0.0
API_PORT=8000
```

### Logging
Logs are configured in `main.py`:
- Level: INFO
- Format: Timestamp - Name - Level - Message
- Output: Console (can be extended to files)

## 📊 Database Schema

The SQLite database stores all classified tickets:

```sql
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    assigned_team TEXT NOT NULL,
    category_confidence REAL,
    priority_confidence REAL,
    latency_ms REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'open'
);
```

## 🛠️ Development

### Project Dependencies
- **pandas**: Data manipulation
- **scikit-learn**: Machine learning models
- **joblib**: Model serialization
- **flask**: Simple web framework
- **fastapi**: Modern API framework
- **uvicorn**: ASGI server
- **pydantic**: Data validation

### Adding New Features

1. **Add new categories**: Update training data and retrain
2. **Custom routing rules**: Modify `routing.py`
3. **Database queries**: Extend `database.py`
4. **API endpoints**: Add to `main.py`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

This project is open source and available under the MIT License.

## 🐛 Troubleshooting

### Models not found
```bash
python Train.py
```

### Port already in use
```bash
# Change port in command
uvicorn main:app --port 8001
```

### Database locked
```bash
# Remove database file and restart
rm tickets.db
```

## 📞 Support

For issues and questions:
- Create an issue in the repository
- Check existing documentation
- Review test files for usage examples

## 🎓 Learning Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [scikit-learn Documentation](https://scikit-learn.org/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

---

**Built with ❤️ using Python, FastAPI, and Machine Learning**