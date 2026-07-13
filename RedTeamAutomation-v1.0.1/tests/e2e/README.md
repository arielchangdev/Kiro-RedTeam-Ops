# End-to-End (E2E) Test Suite

This directory contains comprehensive end-to-end tests for the Red Team Automation system, covering the complete workflow from reconnaissance to reporting.

## Overview

The E2E test suite validates:
- Complete red team exercise workflows
- API endpoint integration
- Frontend-backend integration  
- Data management and cleanup
- Real-time monitoring and WebSocket communication
- Report generation and download
- Security controls and authorization
- Taiwan-specific localization features

## Test Structure

### Core Test Files

- **`conftest.py`** - Test configuration, fixtures, and data management utilities
- **`test_complete_red_team_flow.py`** - Complete red team exercise workflow tests
- **`test_api_integration.py`** - API endpoint integration tests
- **`test_frontend_backend_integration.py`** - Frontend-backend integration tests
- **`test_data_management.py`** - Test data lifecycle and cleanup mechanisms

### Supporting Files

- **`run_e2e_tests.py`** - Comprehensive test runner with reporting
- **`pytest.ini`** - Pytest configuration
- **`requirements-e2e.txt`** - E2E testing dependencies
- **`README.md`** - This documentation file

## Requirements Coverage

The E2E tests cover the following requirements from the specification:

- **1.3** - Reconnaissance automation workflow
- **2.3** - Vulnerability scanning and assessment
- **3.3** - Automated penetration testing
- **4.3** - Persistence and backdoor testing
- **5.3** - Data exfiltration simulation
- **6.3** - Comprehensive reporting and recommendations

## Test Categories

### 1. Complete Red Team Flow Tests
- Full reconnaissance exercise workflow
- Vulnerability scanning integration
- Penetration testing automation
- Persistence mechanism testing
- Data exfiltration simulation
- Report generation workflow
- Security controls enforcement
- Error handling and recovery
- Concurrent exercise execution
- Taiwan localization integration

### 2. API Integration Tests
- CRUD operations for exercises
- Exercise execution API flow
- Report generation and download
- WebSocket real-time updates
- Authentication and authorization
- Error handling and validation
- Pagination and filtering
- Rate limiting
- Content negotiation
- Comprehensive API workflow
- Data validation and sanitization
- Performance and load handling
- Security headers and CORS

### 3. Frontend-Backend Integration Tests
- Exercise management workflow
- Real-time exercise monitoring
- Report generation and download
- Dashboard visualization
- Localization integration
- Error handling integration
- Authentication flow
- Responsive design
- Performance integration

### 4. Data Management Tests
- Test data creation and tracking
- Temporary file management
- Database data cleanup
- Cleanup verification
- Custom cleanup functions
- Test data snapshots
- Concurrent data management
- Data validation integration
- Large dataset management
- Error handling during cleanup
- Data retention policies
- Test isolation and cleanup
- Comprehensive data lifecycle
- Data integrity and consistency
- Data uniqueness guarantees
- Relationship integrity

## Setup and Installation

### Prerequisites

1. Python 3.8 or higher
2. MongoDB (for database tests)
3. Chrome/Chromium browser (for frontend tests)
4. Node.js and npm (for frontend components)

### Installation

1. Install E2E testing dependencies:
```bash
pip install -r tests/e2e/requirements-e2e.txt
```

2. Install Chrome WebDriver:
```bash
# On Ubuntu/Debian
sudo apt-get install chromium-chromedriver

# On macOS with Homebrew
brew install chromedriver

# Or download from https://chromedriver.chromium.org/
```

3. Set up test environment variables:
```bash
export TESTING=true
export DATABASE_NAME=red_team_e2e_test
export LOG_LEVEL=DEBUG
export DISABLE_EXTERNAL_TOOLS=true
```

## Running Tests

### Run All E2E Tests
```bash
# Using the comprehensive test runner
python tests/e2e/run_e2e_tests.py

# Using pytest directly
pytest tests/e2e/ -v
```

### Run Specific Test Suites
```bash
# Complete red team flow tests
pytest tests/e2e/test_complete_red_team_flow.py -v

# API integration tests
pytest tests/e2e/test_api_integration.py -v

# Frontend-backend integration tests
pytest tests/e2e/test_frontend_backend_integration.py -v

# Data management tests
pytest tests/e2e/test_data_management.py -v
```

### Run Tests with Coverage
```bash
pytest tests/e2e/ --cov=src --cov-report=html --cov-report=term-missing
```

### Run Tests in Parallel
```bash
pytest tests/e2e/ -n auto  # Requires pytest-xdist
```

## Test Configuration

### Environment Variables

- `TESTING=true` - Enables test mode
- `DATABASE_NAME=red_team_e2e_test` - Test database name
- `LOG_LEVEL=DEBUG` - Logging level for tests
- `DISABLE_EXTERNAL_TOOLS=true` - Disables external security tools

### Test Markers

- `@pytest.mark.asyncio` - Async test functions
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.slow` - Slow-running tests
- `@pytest.mark.requires_browser` - Tests requiring browser
- `@pytest.mark.requires_database` - Tests requiring database

## Test Data Management

The E2E test suite includes comprehensive test data management:

### Features
- Automatic test data creation and tracking
- Temporary file and directory management
- Database cleanup after tests
- Custom cleanup function registration
- Test data snapshots for debugging
- Concurrent data management support
- Data validation and integrity checks

### Usage
```python
async def test_example(test_data_manager):
    # Create test data
    target = test_data_manager.create_test_target_config("example")
    exercise = test_data_manager.create_test_exercise_result(target)
    
    # Test data is automatically tracked and cleaned up
    # after the test completes
```

## Debugging and Troubleshooting

### Common Issues

1. **Chrome WebDriver Not Found**
   - Install ChromeDriver and ensure it's in PATH
   - Use headless mode for CI environments

2. **Database Connection Errors**
   - Ensure MongoDB is running
   - Check database connection settings

3. **Frontend Tests Failing**
   - Ensure frontend development server is running
   - Check if React components are properly built

4. **Timeout Errors**
   - Increase timeout values in pytest.ini
   - Check for slow network connections

### Debug Mode
```bash
# Run tests with debug output
pytest tests/e2e/ -v -s --tb=long

# Run with Python debugger
pytest tests/e2e/ --pdb

# Generate HTML report
pytest tests/e2e/ --html=tests/e2e/reports/report.html
```

### Test Reports

Test reports are automatically generated in `tests/e2e/reports/`:
- JSON reports for each test suite
- Comprehensive execution summary
- Performance metrics
- Error details and stack traces

## Continuous Integration

### GitHub Actions Example
```yaml
name: E2E Tests
on: [push, pull_request]

jobs:
  e2e-tests:
    runs-on: ubuntu-latest
    services:
      mongodb:
        image: mongo:5.0
        ports:
          - 27017:27017
    
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r tests/e2e/requirements-e2e.txt
    
    - name: Install Chrome
      run: |
        sudo apt-get update
        sudo apt-get install -y chromium-browser chromium-chromedriver
    
    - name: Run E2E tests
      run: python tests/e2e/run_e2e_tests.py
      env:
        TESTING: true
        DATABASE_NAME: red_team_e2e_test
        LOG_LEVEL: DEBUG
        DISABLE_EXTERNAL_TOOLS: true
```

## Performance Considerations

- Tests include performance monitoring and assertions
- Large dataset tests verify scalability
- Concurrent execution tests validate thread safety
- Memory usage is monitored during test execution

## Security Testing

- Authentication and authorization flows
- Input validation and sanitization
- Security headers verification
- CORS configuration testing
- Rate limiting validation

## Contributing

When adding new E2E tests:

1. Follow the existing test structure and naming conventions
2. Use the test data manager for data lifecycle management
3. Include proper cleanup mechanisms
4. Add appropriate test markers
5. Update this documentation
6. Ensure tests are deterministic and can run in isolation

## Maintenance

- Regularly update test dependencies
- Review and update test data as system evolves
- Monitor test execution times and optimize slow tests
- Keep browser drivers up to date
- Review and update test coverage requirements