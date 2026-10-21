# Auth testing
- Login: POST /api/auth/login {"email":"coverdalej72@gmail.com","password":"ProResults2026!"} -> {user, token} + httpOnly cookies
- GET /api/auth/me with cookie or Authorization: Bearer <token>
- Users stored in db.users with bcrypt hash ($2b$), unique index on email
- Brute force: 5 failed attempts per ip:email -> 15 min lockout (login_attempts collection)
- Data isolation: farms/batches filtered by user_id; other user's IDs must return 404
