# HealthCore Public Website

React-based public website for HealthCore with integrated JWT authentication flows for AUTH-02 implementation.

## Features

- **Public Landing Page** — Homepage with clinic directory, services, and authentication links
- **User Registration** — Create new patient accounts with validation
- **User Login** — Secure JWT-based authentication
- **Protected Routes** — Patient dashboard and profile management
- **Profile Management** — Update patient information
- **Automatic 401 Handling** — Global API error handling and session invalidation
- **TypeScript Support** — Full type safety throughout

## Project Structure

```
app/
├── layout.tsx                 # Root layout with metadata
├── globals.css               # Global styles
├── page.tsx                  # Public landing page
├── (public)/                 # Public route group
│   ├── layout.tsx            # AuthProvider wrapper
│   ├── login/page.tsx        # Login form
│   └── register/page.tsx     # Registration form
└── (protected)/              # Protected route group
    ├── layout.tsx            # AuthGuard wrapper
    ├── dashboard/page.tsx    # Patient dashboard
    └── account/
        └── profile/page.tsx  # Profile management

lib/
├── auth.ts                   # Token storage utilities
└── apiClient.ts              # Centralized API client

context/
└── AuthContext.tsx           # Auth state management

components/
└── AuthGuard.tsx             # Route protection component
```

## Running the Project

### Development

```bash
npm install
npm run dev
```

The public website runs on `http://localhost:3001` by default.

### Building

```bash
npm run build
npm start
```

## Configuration

Set the API base URL via environment variables:

```bash
# .env.local
NEXT_PUBLIC_API_URL=http://localhost:3000/api
```

## AUTH-02 Integration

This website implements the complete AUTH-02 flow:

### Phase 1: Utilities
- ✅ Token storage in localStorage (`lib/auth.ts`)
- ✅ Centralized API client with auth headers (`lib/apiClient.ts`)

### Phase 2: Context
- ✅ Auth context for global state management
- ✅ Automatic session initialization on page load
- ✅ Login/logout/register methods

### Phase 3: Routes
- ✅ Public routes: `/`, `/login`, `/register`
- ✅ Protected routes: `/dashboard`, `/account/profile`

### Phase 4: Features
- ✅ Login form with error handling
- ✅ Registration form with validation
- ✅ Protected dashboard
- ✅ Profile management (GET `/auth/me`, PUT `/profiles/me`)
- ✅ Logout functionality
- ✅ Automatic 401 handling with redirect to login

## API Endpoints

The website expects the following endpoints:

| Method | Endpoint       | Purpose |
|--------|----------------|---------|
| POST   | `/auth/login`  | Login with email/password, returns JWT |
| POST   | `/users`       | Register new user |
| GET    | `/auth/me`     | Get current user profile |
| PUT    | `/profiles/me` | Update user profile |

## Testing Checklist

- [ ] Public pages load without authentication
- [ ] Registration creates account and auto-logs in
- [ ] Login with valid credentials works
- [ ] Login with invalid credentials shows error
- [ ] Protected routes redirect unauthenticated users to `/login`
- [ ] Dashboard displays user information
- [ ] Profile page loads and updates correctly
- [ ] Logout clears session and redirects
- [ ] API 401 responses trigger automatic logout and redirect
- [ ] Token persists across page refreshes
- [ ] Token is cleared on logout

## Notes

- No middleware is used for localStorage-based authentication
- All auth checks happen client-side with the AuthGuard component
- The public website does not interfere with the existing backoffice authentication
