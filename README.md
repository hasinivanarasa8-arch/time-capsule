# 📦 Digital Time Capsule (2025)

A simple and creative web-based **Digital Time Capsule** that lets users save memories — text, photos, voice notes, and more — and lock them behind a digital passcode. The project is designed at an **intermediate level**, with beginner-friendly code structure but expandable for advanced features later.

---

## 📝 Introduction
The **Digital Time Capsule** is a fun interactive project where users can store memories such as notes, images, voice recordings, and attachments. Everything is protected by a digital lock (password gate). It is perfect for learning HTML, CSS, and JavaScript fundamentals while implementing real user interactions.

---

## 📂 Dataset / Storage Details
This project does **not use an external dataset**.  
All memory items are stored using:

- **LocalStorage** (browser storage)
- Supports: text notes, images (as Base64), and audio blobs
- No backend required — fully client-side

---

## 🛠️ Installation & Setup

### **Option 1 — Quick Run**
1. Download the project ZIP  
2. Extract it  
3. Open `index.html` in any browser

### **Option 2 — Developer Setup**
```bash
git clone https://github.com/hasinivanarasa8-arch/digital-time-capsule.git
cd digital-time-capsule
```
Then open the folder in VS Code or any editor.

No dependencies, no packages — **completely vanilla HTML/CSS/JS**.

---

## 🔐 How the Project Works (Step-by-Step)

### **1. Digital Lock**
- When the user opens the app, they must enter a passcode.
- JavaScript checks the stored passcode in localStorage.
- If correct → time capsule unlocks.
- If incorrect → error message appears.

### **2. Memory Creation**
Users can:
- Add text messages  
- Upload photos  
- Record voice notes  
- Add dates  
- Save everything into the capsule

Each memory is stored as an object in localStorage.

### **3. Displaying Memories**
- Memories are shown as "memory cards"
- Photos and audio are displayed inline
- Each card includes date, type, and content

### **4. Export Options**
- Export all memories as a **ZIP**
- Export all text memories as **PDF**
- Option to export memories by:  
  - Year  
  - Month  
  - All‑time

---

## 🧠 Model / Logic Explanation

Although there is no ML model, the project uses clear logical modules:

### **1. Storage Model**
```js
{
  id: "unique-id",
  type: "text" | "image" | "audio",
  content: "...",
  date: "YYYY-MM-DD",
}
```

### **2. Audio Recording Logic**
- Uses the browser `MediaRecorder` API  
- Saves audio as Blob  
- Converts Blob → Base64 → stored in localStorage

### **3. ZIP / PDF Export**
- Uses `jsPDF` for PDF generation  
- Uses `JSZip` for ZIP packaging  
- Exports all stored items dynamically

---

## 📊 Results
- Fully functional digital vault
- Works offline and on mobile
- Supports multiple media types
- Smooth UI with hover shadows and transitions
- Tested on Chrome, Edge, Safari, iPhone, and Android

---

## 🖼️ Screenshots

> Replace these with your actual screenshot files.

```

![WhatsApp Image 2025-12-07 at 20 17 47_92597300](https://github.com/user-attachments/assets/e18ffd0c-0898-4334-aacd-2064fbb6890b)


![WhatsApp Image 2025-12-07 at 20 20 27_a1e760e3](https://github.com/user-attachments/assets/26201862-7809-4f76-9686-acebb907060f)


![WhatsApp Image 2025-12-07 at 20 21 09_9d995c7d](https://github.com/user-attachments/assets/fd86e291-c762-4e16-95ac-b5f4eec52abb)


![WhatsApp Image 2025-12-07 at 20 22 39_d3a572ff](https://github.com/user-attachments/assets/fa1a265f-8e0c-46b9-8646-8dd749bee10e)


```

---

## 🚀 Future Improvements
Here are enhancements you can add later:

- Cloud backup using Firebase  
- Unlock with Face ID / fingerprint (WebAuthn)
- AI-generated summaries of memories  
- Dark mode theme  
- Share capsule with a partner via a secret link  
- Password recovery using security questions  
- More animations + custom themes  
- Folder system inside the capsule  

---
