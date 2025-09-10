# Talk2Data Development Workflow

## 🔧 Backend Development Best Practices

### File Change Batching
The backend server is configured to batch multiple Python file changes together to prevent rapid restarts:

- **Reload Delay**: 2 seconds between file changes
- **File Filtering**: Only `.py` files in the `backend` directory trigger restarts
- **Batching**: Multiple file changes within 2 seconds are batched together

### Testing Workflow

#### 1. Making Multiple Changes
When you need to modify multiple Python files in a single debugging session:

```bash
# Make all your changes to Python files
# Example: editing main.py, duckdb_service.py, intent_classifier.py
```

#### 2. Wait for Server Restart
**Always wait at least 60 seconds** after making changes before testing:

```bash
# Use the testing helper script
.\test_backend.ps1

# Or manually wait and test
# Wait 60+ seconds, then test your changes
```

#### 3. Verify Server Status
Check that the server has fully restarted:

```bash
# Check if server is responding
curl http://localhost:8000

# Check server logs for restart completion
# Look for "Application startup complete" or similar messages
```

### Development Commands

#### Start Backend
```bash
.\run_backend.ps1
```

#### Test Backend (with proper delays)
```bash
.\test_backend.ps1
```

#### Test Specific Endpoints
```bash
# Health check
curl http://localhost:8000

# Models endpoint
curl http://localhost:8000/api/models

# DuckDB catalog
curl http://localhost:8000/api/duckdb-catalog
```

### File Change Behavior

#### ✅ Will Trigger Restart
- Changes to any `.py` file in `backend/` directory
- Examples: `main.py`, `services/duckdb_service.py`, `config/config.py`

#### ❌ Will NOT Trigger Restart
- Changes to `.txt`, `.md`, `.json`, `.csv`, `.db`, `.log` files
- Changes to frontend files
- Changes to configuration files (non-Python)
- Changes to data files in `demo_data/` or `demo_database/`

### Troubleshooting

#### Server Not Responding
1. Check if port 8000 is in use: `netstat -an | findstr :8000`
2. Kill existing processes: `taskkill /f /im python.exe`
3. Restart backend: `.\run_backend.ps1`

#### Changes Not Reflected
1. Ensure you're editing `.py` files in the `backend/` directory
2. Wait at least 60 seconds after making changes
3. Check server logs for restart messages
4. Use `.\test_backend.ps1` to verify server status

#### Rapid Restarts
- The server batches changes with a 2-second delay
- Multiple file changes within 2 seconds are batched together
- This prevents rapid restart loops during development

### Testing Structured Data

#### Test Prompts for ZeroETL
```bash
# Basic data exploration
"Show me all the medical devices in the Medtronics database"

# Sales analysis
"What are the total sales by product category?"

# Device performance
"What is the success rate for each medical device?"

# Complex queries
"Show me the relationship between device approval year and success rate"
```

#### Verify Data Sources
```bash
# Check DuckDB catalog
curl http://localhost:8000/api/duckdb-catalog

# Upload test data
curl -X POST -F "files=@test_data.csv" http://localhost:8000/api/upload-structured
```

### Performance Tips

1. **Batch Changes**: Make all Python file changes at once, then wait 60+ seconds
2. **Use Testing Script**: Always use `.\test_backend.ps1` after changes
3. **Monitor Logs**: Watch server logs for restart completion
4. **Avoid Rapid Edits**: Don't make changes every few seconds

### Common Issues

#### Issue: Server keeps restarting
**Solution**: Check for syntax errors in Python files or circular imports

#### Issue: Changes not reflected
**Solution**: Ensure you're editing `.py` files in `backend/` and wait 60+ seconds

#### Issue: Port 8000 in use
**Solution**: Kill existing processes and restart

#### Issue: SQLite extension errors
**Solution**: Check DuckDB service logs and ensure proper extension loading

---

## 🚀 Quick Start Commands

```bash
# Start backend (with optimized reload settings)
.\run_backend.ps1

# Wait 60+ seconds after making changes, then test
.\test_backend.ps1

# Start frontend
npm run start:frontend
```

## 📊 Monitoring

- **Backend**: http://localhost:8000
- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs
- **DuckDB Catalog**: http://localhost:8000/api/duckdb-catalog
