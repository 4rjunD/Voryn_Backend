# 🚀 HOW TO START VORYN MVP

## ✅ **Easiest Way (3 Steps)**

### **Step 1: Open PowerShell**
- Press `Windows Key + X`
- Click "Windows PowerShell" or "Terminal"

### **Step 2: Navigate to Project**
```powershell
cd "C:\Users\Tejash Gupta\Desktop\vorynbackend"
```

### **Step 3: Run the Server**
```powershell
python app_mvp_fixed.py
```

---

## 🎯 **Alternative: Use Batch File**

Just double-click: **`RUN_MVP.bat`**

---

## ✅ **What You'll See**

When it starts successfully, you'll see:

```
======================================================================
🚀 Starting Voryn MVP v2.0
======================================================================
✅ TRUE Revenue Pipeline: Available
   Data Sources: 17
⚠️  VorynAgent not available: ...
💡 Using TRUE Revenue Pipeline only (this is fine for MVP)
📍 Server: http://localhost:8000
📚 Docs: http://localhost:8000/docs
======================================================================
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

---

## 🌐 **Then Open Your Browser**

Go to: **http://localhost:8000**

You should see your Voryn frontend!

---

## ⚠️ **If You See Errors**

### **Error: "can't open file"**
- **Problem:** Wrong directory
- **Fix:** Make sure you're in `vorynbackend` folder, not `venv`

### **Error: "Module not found"**
- **Problem:** Missing dependencies
- **Fix:** `pip install -r requirements.txt`

### **Error: "Port 8000 already in use"**
- **Problem:** Another server running
- **Fix:** Close other terminals or change port

---

## 🎉 **Success Indicators**

✅ You see "Uvicorn running on http://0.0.0.0:8000"
✅ No errors in the console
✅ Frontend loads at http://localhost:8000
✅ You can see Chevron with real data!

---

**Ready? Run: `python app_mvp_fixed.py`** 🚀


