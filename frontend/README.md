# Voryn Frontend

Interactive web interface for the Voryn Tax Evasion Detection System.

## Features

### 🔐 Authentication
- Simple login page with demo credentials
- Secure session management
- User role-based access

### 🗺️ Risk Assessment Map
- Interactive map showing company locations
- Color-coded risk indicators (Red/Yellow/Green)
- Click on flags to view detailed analysis
- Filter by risk level
- Real-time data refresh

### 🏢 Company Analysis
- Comprehensive company listing
- Search and filter functionality
- Detailed risk metrics
- Tax gap analysis
- Discrepancy scoring

### 📊 Performance Metrics
- Model accuracy tracking
- Detection rate monitoring
- False positive rate analysis
- Processing time metrics
- Interactive charts and graphs
- Real-time performance updates

### 📤 Data Upload & AI Analysis
- Drag-and-drop file upload
- Support for CSV, Excel, JSON, PDF files
- AI-powered automated analysis
- Custom analysis configuration
- Progress tracking

### 🔍 Detailed Analysis Views
- **Simple Explanations**: Plain English descriptions
- **Complex Analysis**: Advanced risk factors and technical details
- **Mathematical Models**: Equations and formulas using Gemini 2.5 Flash
- Risk factor scoring
- Sector comparisons

## Technology Stack

- **HTML5**: Semantic markup and structure
- **CSS3**: Modern styling with Grid and Flexbox
- **Vanilla JavaScript**: No frameworks, pure JS
- **Chart.js**: Interactive data visualization
- **Font Awesome**: Icon library
- **Responsive Design**: Mobile-first approach

## Design System

### Color Palette
- **Primary**: #667eea (Blue)
- **Secondary**: #764ba2 (Purple)
- **Background**: #f5f5f5 (Light Gray)
- **Text**: #333 (Dark Gray)
- **Success**: #6bcf7f (Green)
- **Warning**: #ffd93d (Yellow)
- **Danger**: #ff6b6b (Red)

### Typography
- **Font Family**: Segoe UI, Tahoma, Geneva, Verdana, sans-serif
- **Headings**: Bold, hierarchical sizing
- **Body Text**: 16px, 1.6 line height
- **Code**: Courier New, monospace

## File Structure

```
frontend/
├── index.html          # Main HTML structure
├── styles.css          # All CSS styles
├── script.js           # Main JavaScript application
├── api.js              # API integration layer
└── README.md           # This file
```

## API Integration

The frontend integrates with the Voryn backend API:

### Endpoints Used
- `POST /analyze` - Start new analysis
- `GET /analysis/{id}` - Get analysis results
- `GET /metrics/{id}` - Get performance metrics
- `POST /upload` - Upload data files
- `GET /download/{id}/{format}` - Download results
- `GET /health` - Health check
- `GET /analyses` - List all analyses

### Fallback Mode
If the backend API is not available, the frontend automatically switches to demo mode with mock data.

## Usage

### Demo Credentials
- **Username**: admin
- **Password**: voryn2024

### Navigation
1. **Risk Map**: View companies on interactive map
2. **Companies**: Browse and search company data
3. **Performance**: Monitor model metrics and charts
4. **Data Upload**: Upload new datasets for analysis

### Company Analysis
Click on any company flag or row to view:
- Risk assessment summary
- Key financial metrics
- Simple explanations in plain English
- Complex technical analysis
- Mathematical models and equations

## Responsive Design

The interface is fully responsive and works on:
- Desktop computers (1200px+)
- Tablets (768px - 1199px)
- Mobile phones (320px - 767px)

## Browser Support

- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

## Development

### Local Development
1. Open `index.html` in a web browser
2. No build process required
3. All dependencies loaded via CDN

### Backend Integration
1. Ensure Voryn backend is running on `http://localhost:8000`
2. Frontend will automatically connect to API
3. Falls back to demo mode if API unavailable

## Features in Detail

### Risk Assessment Map
- Visual representation of company locations
- Color-coded risk levels:
  - 🔴 Red: High Risk (discrepancy score > 0.7)
  - 🟡 Yellow: Medium Risk (discrepancy score 0.4-0.7)
  - 🟢 Green: Low Risk (discrepancy score < 0.4)
- Interactive filtering by risk level
- Click to view detailed analysis

### Company Analysis
- Sortable table with all company data
- Search by company name
- Filter by sector
- Risk level indicators
- Financial metrics display
- Action buttons for detailed view

### Performance Metrics
- Real-time model accuracy tracking
- Detection rate monitoring
- False positive rate analysis
- Processing time metrics
- Interactive charts:
  - Accuracy over time (line chart)
  - Risk distribution (doughnut chart)
- Auto-refresh capabilities

### Data Upload
- Drag-and-drop file upload
- Support for multiple file formats
- Progress tracking
- AI-powered analysis options:
  - Automated analysis
  - Custom configuration
- File validation and error handling

### Detailed Analysis
Each company analysis includes three levels:

#### Simple Explanation
- Plain English descriptions
- Key risk factors
- Easy-to-understand reasoning
- Bullet-point summaries

#### Complex Analysis
- Advanced risk factors
- Technical details
- Risk scoring breakdown
- Sector comparisons
- External signal analysis

#### Mathematical Models
- Revenue estimation equations
- Tax gap calculations
- Risk score formulas
- Model coefficients
- Statistical significance

## Security Features

- Input validation
- File type checking
- XSS prevention
- CSRF protection
- Secure API communication

## Performance Optimizations

- Lazy loading of charts
- Efficient DOM manipulation
- Minimal API calls
- Cached data storage
- Responsive image loading

## Accessibility

- Semantic HTML structure
- ARIA labels and roles
- Keyboard navigation
- Screen reader support
- High contrast support
- Focus indicators

## Future Enhancements

- Real-time notifications
- Advanced filtering options
- Export functionality
- User management
- Audit logging
- Mobile app version
