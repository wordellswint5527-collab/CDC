@echo off
echo ========================================
echo    Data Warehouse Gemini Store
echo ========================================
echo.

echo [1/6] Khoi dong Docker containers...
docker-compose up -d
if %errorlevel% neq 0 (
    echo ❌ Loi khoi dong Docker containers
    pause
    exit /b 1
)
echo ✅ Docker containers da khoi dong
echo.

echo [2/6] Cho database khoi dong (30 giay)...
timeout /t 30 /nobreak > nul
echo ✅ Da cho xong
echo.

echo [3/6] Kiem tra ket noi database...
python config/database_config.py
if %errorlevel% neq 0 (
    echo ❌ Loi ket noi database
    echo Hay kiem tra Docker containers co dang chay khong
    pause
    exit /b 1
)
echo ✅ Ket noi database thanh cong
echo.

echo [4/6] Thiet lap database...
python scripts/setup_database.py
if %errorlevel% neq 0 (
    echo ❌ Loi thiet lap database
    pause
    exit /b 1
)
echo ✅ Thiet lap database thanh cong
echo.

echo [5/6] Tao du lieu mau...
python scripts/generate_mock_data.py
if %errorlevel% neq 0 (
    echo ❌ Loi tao du lieu mau
    pause
    exit /b 1
)
echo ✅ Tao du lieu mau thanh cong
echo.

echo [6/6] Chay ETL pipeline...
python scripts/etl_pipeline.py
if %errorlevel% neq 0 (
    echo ❌ Loi ETL pipeline
    pause
    exit /b 1
)
echo ✅ ETL pipeline thanh cong
echo.

echo ========================================
echo 🎉 Du an da san sang!
echo ========================================
echo.
echo 📊 Truy cap Metabase: http://localhost:3000
echo 📚 Xem huong dan: docs/HUONG_DAN_CHI_TIET.md
echo.
echo 💡 De tao dashboard tu dong, chay:
echo    python scripts/create_metabase_dashboard.py
echo.
pause

