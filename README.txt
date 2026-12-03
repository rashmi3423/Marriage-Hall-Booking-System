MARRIAGE HALL BOOKING SYSTEM - EXECUTABLE PROTOTYPE
==================================================
Technology: Python, Flask, SQLite, HTML/CSS

WINDOWS SETUP
1. Install Python 3.10 or newer from https://www.python.org/downloads/ (select "Add Python to PATH").
2. Extract the ZIP folder.
3. Open Command Prompt inside the extracted folder.
4. Run:
   py -m venv .venv
   .venv\Scripts\activate
   py -m pip install -r requirements.txt
   py app.py
5. Open http://127.0.0.1:5000 in your browser.

MAC / LINUX
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python app.py
Then open http://127.0.0.1:5000

ADMIN LOGIN
Email: admin@hall.com
Password: admin123

CUSTOMER LOGIN
Register a new customer account from the Register page.

IMPLEMENTED SRS FUNCTIONALITIES
- Customer registration and login
- Password hashing in the database
- User profile setup and editing
- Password reset prototype flow (email identity + new password; no real OTP/email)
- Hall search by location
- Filters by price range, guest capacity and facilities
- Hall detail pages and approved-date availability listing
- Booking request with date, slot and capacity validation
- Prevention of overlapping pending/approved booking requests
- Customer booking status tracking
- Admin dashboard to view booking requests
- Admin approval/rejection with conflict check
- Admin add, edit and delete hall management

NOT IMPLEMENTED / FUTURE SCOPE
- Actual email/SMS OTP and verification links
- Online payment gateway
- Automated email/SMS alerts
- Customer ratings/reviews

DATABASE
The SQLite database file hall.db is created automatically on first run. To reset demo data, stop the app and delete hall.db; it will be recreated on next launch.

ACADEMIC DEMO NOTES
This is a local academic prototype, not a production booking service. The password reset page is a simplified demonstration and does not verify email ownership. Before public deployment, configure a strong SECRET_KEY, CSRF protection, HTTPS, real OTP/email verification, backups and production-grade authentication.
