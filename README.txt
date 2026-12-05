SNAP VANISH by Sufyan — PC App (Windows)
=========================================
Ye extension se aagay ki cheez hai: ye app tumhare webcam ko process
karke aik VIRTUAL CAMERA bana deti hai. Phir WhatsApp Desktop, Zoom,
Teams, Discord, Meet — jis app mein bhi camera select hota hai, wahan
yehi dust-wala effect chalega.

PEHLE YE 2 CHEEZEIN (sirf aik dafa, dono free)
----------------------------------------------
1) OBS Studio — obsproject.com se install karo.
   (OBS kholna bhi nahi padega — sirf us ka virtual camera driver chahiye)
   Pehli dafa OBS khol kar aik dafa "Start Virtual Camera" phir
   "Stop Virtual Camera" kar dena — is se driver Windows mein register
   ho jata hai.
2) Python 3.12 — python.org se install karo, install ke waqt neeche
   "Add python.exe to PATH" par TICK zaroor lagana.
   NOTE: Python 3.13 par mediapipe (haath wali tracking) nahi chalti —
   is liye 3.12 hi lagana. Agar pehle se 3.13 hai to fikar nahi,
   3.12 us ke sath alag install ho jata hai, setup khud 3.12 chun lega.

PHIR
----
3) Is folder mein SETUP.bat chalao (internet lagega, 2-3 minute)
4) START-Snap-Vanish.bat chalao — app ki window khul jayegi

ISTEMAL
-------
1) App mein apna camera nazar ayega
2) Frame se bahir jao -> "Background Capture" dabao (khaali kamra save)
3) Wapas frame mein aao
4) Snap ya taali bajao — dust ban kar gayab! Dobara snap — wapas.
   (Ya "Vanish / Wapas" button dabao)
6) SHADOW CLONE: "Shadow Clone" button dabao — tumhare dayen bayen
   do clone kharay ho jayenge jo tumhari har harkat copy karenge!
   Dobara dabane par poof karke gayab.
5) Jis app mein kamaal dikhana hai (WhatsApp Desktop waghera), us ki
   settings mein ja kar CAMERA: "OBS Virtual Camera" select karo

MIC BHI KHUD BAND KARNA HAI? (optional)
---------------------------------------
VB-Cable (vb-audio.com, free) install karo. Phir:
- Snap Vanish app khud use pehchan legi
- WhatsApp/Zoom ki settings mein MIC: "CABLE Output" select karo
- Ab vanish par tumhara mic bhi khud band ho jayega, wapas ane par khul jayega
VB-Cable na lagao to bhi camera wala effect chalega — bas mic us app
ke button se band karna hoga.

JUTSU FX — RASENGAN + CHIDORI (naya!)
-------------------------------------
App haath ko pehchanti hai (MediaPipe tracking):
- KHULI HATHELI camera ko dikhao -> hatheli par RASENGAN charge hota
  hai — neeli ghunti hui gend, jitni der khula rakho ge utni bari
  aur tez hoti jayegi
- BAND MUTTHI karo -> CHIDORI! Haath ke gird bijli karakne lagegi
- Dono haathon par alag alag effect aik sath bhi chal sakta hai
  (aik par Rasengan, doosre par Chidori)
- "Jutsu FX On/Off" button se ye hissa band bhi ho sakta hai

NOTE
----
- Camera/laptop bilkul still rakho, roshni aik jaisi rakho
- Jutsu FX ke liye kamray mein achi roshni rakho — haath saaf nazar
  ana chahiye, warna tracking atakti hai
- Pehli dafa app ki apni window mein hi test karo — virtual camera
  har app mein waisa hi nazar ayega jaisa preview mein dikhta hai
