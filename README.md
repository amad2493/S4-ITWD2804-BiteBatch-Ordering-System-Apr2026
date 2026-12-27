# BiteBatch: Synchronized Web-Based Canteen Ordering System (Sem 4, ITWD2804, Apr 2026)

Academic Project Paper (**ITWD2804**) for the Diploma in Information Technology at **UNITAR International University** (Jan 2026 - Apr 2026).

BiteBatch is a web-based group ordering prototype designed to replace manual verbal canteen orders and manual bill splitting. Students join a shared ordering room using a unique 6-digit code, while the backend automatically calculates individual shares with 6% SST and updates payment badges (`Unpaid` / `Paid`) for both group members and canteen vendors.

## Documentation

- [Project Presentation (PDF)](docs/BiteBatch_Presentation.pdf)

*(The full written project paper report is omitted from this public repo for privacy.)*

## Project Structure

```text
BiteBatch-Ordering-System/
|-- app.py                          # Flask backend, auth, room sync, SST logic
|-- templates/
|   `-- index.html                  # Responsive frontend UI
|-- BiteBatchDB/
|   `-- BiteBatchDB.sqlproj         # SQL Server database project file
|-- docs/
|   `-- BiteBatch_Presentation.pdf  # Project presentation slides
|-- requirements.txt                # Python dependencies (Flask, pyodbc)
`-- README.md
```

## How to Run Locally

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Set up **Microsoft SQL Server Express** locally with a database named `BiteBatchDB` containing the four tables below (`Users`, `Sessions`, `Menu`, `OrderItems`), and confirm the instance name in `app.py` (`get_db_connection()`) matches your SSMS instance (default: `localhost\SQLExpress`).
3. Start the Flask development server:
   ```bash
   python app.py
   ```
4. Open the local URL shown in the terminal (default: `http://127.0.0.1:5000`).

## Problem Statement

- Manual verbal canteen orders cause queues and order mistakes during peak lunch hours.
- Group dining forces students to calculate individual shares and 6% SST by hand.
- Vendors lack a simple digital view to track active group orders and payment status.

## System Architecture

- **Backend:** Python (Flask) for API routing, 6-digit room generation, and automated 6% SST calculation
- **Frontend:** Responsive HTML, CSS, and JavaScript interface
- **Database:** Microsoft SQL Server Express connected via `pyodbc`
- **IDE:** Visual Studio Code

## Database Design (4 Core Tables)

| Table | Purpose |
| --- | --- |
| `Users` | Stores user accounts and separates `Student` and `Vendor` roles (`UserRole`) |
| `Sessions` | Uses a unique 6-digit `RoomCode` as primary key, linked to `HostID` and `SessionStatus` |
| `Menu` | Stores food items, prices, and availability toggle (`IsAvailable`) |
| `OrderItems` | Tracks live shared cart items, `PriceAtOrder`, quantities, and `PaymentStatus` (`Unpaid` / `Paid`) |

## Key Features

- **6-Digit Room Management:** Generates a unique 6-digit room code stored in SQL Server so group members can join a shared cart without complex links.
- **Role-Based Views:** Separates student ordering views from vendor menu/order management via `UserRole`.
- **Automated 6% SST Calculation:** Computes subtotals and applies a `1.06` multiplier in backend logic using menu base prices.
- **Live Payment Badges:** Updates item status from `Unpaid` to `Paid` in the database so everyone in the room sees updated status.

## Technical Challenges Addressed

- **SQL Server Express + `pyodbc` Connectivity:** Configured local drivers, confirmed the SQL Server Express instance name, and refined the `get_db_connection()` connection string for stable database links.
- **Multi-Session Sync:** Structured SQL `JOIN` queries and JSON API responses so multiple browser sessions reflect the same live cart state without WebSocket overhead.

## Functional / UAT Test Results

| Test ID | Feature | Input / Action | Expected Result | Status |
| --- | --- | --- | --- | --- |
| T-01 | Room Generation | Click "Create Room" | Unique 6-digit code created in DB | Pass |
| T-02 | Room Joining | Enter valid 6-digit code | User enters the shared session | Pass |
| T-03 | Cart Sync | Add item to cart | Item appears for all users in the room | Pass |
| T-04 | SST Calculation | Add items to cart | Final total includes correct 6% SST | Pass |
| T-05 | Status Update | Mark as "Paid" | "Paid" badge appears on Vendor KDS | Pass |
