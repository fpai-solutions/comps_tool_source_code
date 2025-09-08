# FPAI Comps & Diagnosis Tool

A Flask-based real estate analysis tool that provides intelligent market insights and comparable property analysis using SERP API and data analysis.

## Features

- **Multiple Analysis Modes:**
  - Explain why a home isn't selling
  - Competitor analysis (nearby actives)
  - Quick comps & fair-price estimate
  - Price-drop strategy
  - Listing upgrade checklist

- **Advanced Filtering:**
  - ZIP code-based search
  - Configurable radius (0.5-5 miles)
  - Bedroom/bathroom filters
  - Square footage ranges

- **Rich Data Visualization:**
  - Interactive charts using Chart.js
  - Summary cards with key metrics
  - Detailed comparable properties table
  - Actionable recommendations

- **Export Capabilities:**
  - PDF reports with professional formatting
  - CSV exports for data analysis
  - Print-ready HTML reports

## Installation

1. **Clone and navigate to the project:**
   ```bash
   cd comps_tool
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your actual API keys
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

5. **Access the application:**
   Open your browser and go to `http://localhost:5000`

## Azure Deployment

This application is configured for Azure App Service deployment:

1. **Deploy to Azure App Service:**
   - Create an Azure App Service (Python 3.11)
   - Deploy the code to Azure
   - The app will automatically use Waitress WSGI server in Azure

2. **Environment Variables (Required):**
   - `GEMINI_API_KEY`: Your Google Gemini API key for AI analysis
   - `SERP_API_KEY`: Your SERP API key for search functionality
   - `SERP_ENGINE`: Search engine to use (default: 'google')
   - `PORT`: Port number (default: 5000)
   - `FLASK_DEBUG`: Set to 'true' for debug mode (default: 'false')

3. **Health Check Endpoints:**
   - `/health`: Detailed health check with memory usage and service status
   - `/ready`: Simple readiness check for load balancer

4. **Azure-specific optimizations:**
   - SERP API integration for reliable search results
   - Memory-optimized for Azure environment
   - Automatic WSGI server selection based on environment
   - No browser dependencies for better performance

## Usage

### Basic Workflow

1. **Select Analysis Mode:** Choose from 5 different analysis types based on your needs
2. **Enter Listing URL:** Provide a Redfin listing URL to analyze
3. **Configure Filters:** Set optional filters for comparable properties
4. **Run Analysis:** Click "Run Analysis" to start the process
5. **Review Results:** Examine charts, tables, and recommendations
6. **Export Data:** Download PDF reports or CSV data

### Analysis Modes

- **Explain why this home isn't selling:** Identifies pricing issues and market positioning problems
- **Competitor analysis:** Analyzes nearby active listings for competitive insights
- **Quick comps & fair-price estimate:** Provides rapid market valuation
- **Price-drop strategy:** Recommends optimal pricing strategies
- **Listing upgrade checklist:** Suggests improvements for listing presentation

### Filter Options

- **ZIP Code:** Target specific geographic areas
- **Radius:** Search radius from 0.5 to 5 miles
- **Beds/Baths:** Filter by bedroom and bathroom count
- **Square Footage:** Set minimum and maximum size ranges

## Technical Details

### Architecture

- **Backend:** Flask web framework
- **Search API:** SERP API for reliable search results
- **Frontend:** Bootstrap 5 + Chart.js
- **Data Processing:** Python with requests library

### Data Sources

The tool uses SERP API to search for real estate data from various sources. **Important Note:** This is for educational/demo purposes. In production, consider using licensed real estate data APIs to comply with website Terms of Service.

### Search Features

- **SERP API Integration:** Reliable search results from multiple sources
- **Error Handling:** Graceful fallbacks for missing data
- **Data Normalization:** Consistent formatting of property data
- **Rate Limiting:** Built-in API rate limiting

### Security Considerations

- Input validation for URLs and parameters
- API key management through environment variables
- Error handling for network issues
- Memory management for large datasets

## API Endpoints

- `GET /` - Main application interface
- `POST /analyze` - Run property analysis
- `GET /export/csv?run_id=<id>` - Download CSV report
- `GET /export/pdf?run_id=<id>` - Download PDF report

## Customization

### Adding New Analysis Modes

1. Add mode option to the dropdown in `templates/index.html`
2. Implement analysis logic in `generate_mode_analysis()` function
3. Update the frontend to handle new mode-specific data

### Modifying Search Logic

1. Update search queries in `search_with_serp_api()` and `search_comps_with_serp()`
2. Adjust search parameters and filters as needed
3. Add new data fields to the extraction process

### Styling Changes

The application uses the exact UI styles from the FPAI design system:
- Primary color: `#007bff`
- Background gradient: `linear-gradient(135deg, #ff0000 0%, #fa8975 100%)`
- Font family: Inter
- Border radius: 12px-20px
- Box shadows: `0 20px 40px rgba(0,0,0,0.1)`

## Troubleshooting

### Common Issues

1. **API Key Issues:**
   - Ensure GEMINI_API_KEY and SERP_API_KEY are set in .env file
   - Verify API keys are valid and have sufficient credits

2. **Port Already in Use:**
   Change the port in `app.py` line: `app.run(debug=True, port=5002)`

3. **Search Errors:**
   - Check internet connection
   - Verify SERP API key and credits
   - Check API rate limits

### Performance Optimization

- Use smaller radius for faster results
- Limit the number of comparable properties
- Consider caching results for repeated analyses

## License

This project is for educational purposes. Please respect API Terms of Service when using search functionality.

## Support

For issues or questions, please check the troubleshooting section or review the code comments for implementation details. 