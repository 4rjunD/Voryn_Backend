# 🚀 How to Run the MVP

## Quick Start

### **Option 1: Use the Batch File (Easiest)**
Double-click `RUN_MVP.bat` in the project folder.

### **Option 2: Command Line**

**Make sure you're in the correct directory:**
```powershell
cd "C:\Users\Tejash Gupta\Desktop\vorynbackend"
```

**Then run:**
```powershell
python app_mvp_fixed.py
```

---

## ⚠️ Common Error

If you see:
```
can't open file 'C:\\Users\\Tejash Gupta\\Desktop\\vorynbackend\\venv\\app_mvp_fixed.py'
```

**Problem:** You're in the `venv` directory instead of the project root.

**Solution:** Navigate to the project root first:
```powershell
cd "C:\Users\Tejash Gupta\Desktop\vorynbackend"
```

Then run:
```powershell
python app_mvp_fixed.py
```

---

## ✅ Correct Directory Structure

```
vorynbackend/
├── app_mvp_fixed.py    ← You need to be HERE
├── frontend/
├── data/
├── ingest_real/
├── venv/               ← NOT here!
└── ...
```

---

## 🎯 After Starting

1. Wait for: `📍 Server: http://localhost:8000`
2. Open browser: http://localhost:8000
3. See your frontend with real Chevron data!

---

**The server should start successfully once you're in the correct directory!** ✅


