# Authentication Implementation Documentation

## Overview

This application implements a simple JWT-based authentication system using jose (JWT library).
It is designed as a temporary authentication feature for showing a portfolio to specific people.

## Implementation Details

### Authentication Method

- **JWT (JSON Web Token) Based Authentication**
- Uses jose library
- Session management via cookies
- Username + Password authentication

### Features

1. ✅ Login functionality (`/login`)
2. ✅ Logout functionality (header button)
3. ✅ Automatic redirect for unauthenticated users
4. ✅ Multiple accounts managed via environment variables
5. ✅ Session expiration (7 days)
6. ✅ Multi-layer defense (Middleware + BFF)
7. ✅ Internal API key for FastAPI communication

## Setup Instructions

### 1. Environment Variable Configuration

Create a `.env.local` file and configure the following environment variables:

```bash
# JWT secret key for signing tokens (32+ characters recommended)
AUTH_SECRET=your-super-secret-key-at-least-32-characters-long-please-change-this

# Authentication accounts (JSON array format)
AUTH_ACCOUNTS='[{"username":"admin","password":"password123"},{"username":"guest","password":"guestpass456"}]'

# Internal API Key for Next.js → FastAPI communication
INTERNAL_API_KEY=nextjs-to-fastapi-internal-communication-key-please-change-this

# Maximum chat history count to send to external API
MAX_CHAT_HISTORY=6
```

**Important Notes:**

- `AUTH_SECRET` must be 32+ characters random string
- `AUTH_ACCOUNTS` is a JSON array format supporting multiple accounts
- `INTERNAL_API_KEY` should be different from `AUTH_SECRET`
- Passwords are stored in plain text (suitable for basic authentication level)

### 2. Generate Secure Keys

For production environments:

```bash
# For AUTH_SECRET (32+ characters)
openssl rand -base64 32

# For INTERNAL_API_KEY
openssl rand -base64 24

# Or use hex format
openssl rand -hex 16
```

### 3. Start Application

```bash
npm run dev
```

### 4. Access

- Application: http://localhost:3000
- First access automatically redirects to `/login`

## File Structure

```
/app
├── middleware.ts                      # Auth check & redirect handling
├── lib/
│   ├── session.ts                    # JWT generation & verification logic
│   └── auth.ts                       # Authentication logic (password verification)
├── app/
│   ├── login/
│   │   └── page.tsx                  # Login page UI
│   ├── api/
│   │   ├── auth/
│   │   │   ├── login/
│   │   │   │   └── route.ts          # Login API endpoint
│   │   │   └── logout/
│   │   │       └── route.ts          # Logout API endpoint
│   │   └── chat/
│   │       └── route.ts              # Chat API with auth verification
│   ├── layout.tsx                    # Root layout (header added)
│   └── page.tsx                      # Chat page (protected)
├── components/
│   ├── Header.tsx                    # Header component (logout button)
│   └── ui/                           # shadcn/ui components
└── env.local.example                 # Environment variable example
```

## Key Component Descriptions

### lib/session.ts

Handles JWT token generation and verification.

- `createSession(username)`: Generate JWT and set cookie on successful login
- `verifySession()`: Retrieve and verify session from cookie (for Server Components)
- `deleteSession()`: Delete session cookie
- `verifyToken(token)`: Directly verify token (for Middleware)

**Session Details:**

- Expiration: 7 days
- Cookie attributes: HttpOnly, Secure (production), SameSite=Lax
- Algorithm: HS256

### lib/auth.ts

Handles authentication logic.

- `getAuthAccounts()`: Load account information from environment variables
- `verifyCredentials(username, password)`: Verify username and password

**Account Format:**

```typescript
type AuthAccount = {
  username: string;
  password: string;
};
```

### middleware.ts

Intercepts all requests to perform authentication checks.

- `/login` and `/api/auth/login` do not require authentication
- All other paths verify session cookie
- Redirects to `/login` if unauthenticated
- Excludes static files (`_next/static`, `_next/image`, `favicon.ico`)

**Protection Strategy:**

- First line of defense
- Early blocking of unauthenticated requests
- Reduces unnecessary processing

### app/login/page.tsx

Login page UI.

- Uses shadcn/ui components
- Username and password input form
- POST request to `/api/auth/login`
- Redirects to `/` on success
- Displays error messages on failure

**Features:**

- Loading state during submission
- Error handling
- Input validation
- Accessible form elements

### app/api/auth/login/route.ts

Login API endpoint.

- Receives username and password
- Authenticates via `verifyCredentials()`
- Generates JWT via `createSession()` on success
- Returns 401 error on failure

**Response Format:**

```json
// Success
{ "success": true }

// Failure
{ "error": "Invalid credentials" }
```

### app/api/auth/logout/route.ts

Logout API endpoint.

- Deletes session cookie
- Returns success response

**Response Format:**

```json
{ "success": true }
```

### components/Header.tsx

Header component.

- Displays title and logout button
- Hidden on `/login` page
- Calls `/api/auth/logout` on logout button click
- Redirects to `/login` after logout

**Features:**

- Loading state during logout
- Error handling
- Responsive design

### app/api/chat/route.ts

Chat API endpoint (BFF).

- **Session Verification**: Checks authentication via `verifySession()`
- **Early Blocking**: Immediately blocks unauthenticated requests with 401 error
- **FastAPI Proxy**: Only forwards authenticated requests to FastAPI
- **User Information**: Passes username to FastAPI via `X-User` header
- **API Key**: Sends `X-API-Key` header for internal communication

**Authentication Flow:**

1. Verify session at beginning of handler
2. Return 401 if session invalid
3. Log username for audit trail
4. Forward request to FastAPI with user context

This implementation allows FastAPI to focus on business logic without worrying about authentication.

## Security Details

### Multi-layer Defense Architecture

This application implements multi-layer defense:

**Layer 1: Middleware (`middleware.ts`)**

- Intercepts all requests
- Redirects unauthenticated users to `/login`
- Excludes static files and auth APIs
- First line of defense

**Layer 2: BFF (`app/api/chat/route.ts`)**

- Re-verifies session on chat API requests
- Prevents sending unauthenticated requests to FastAPI
- Logs user information
- Second line of defense

**Layer 3: FastAPI (Optional)**

- No authentication required in development
- Can protect internal communication with API Key in production
- Focuses on business logic

### Implemented Security Measures

1. ✅ **JWT Signing**: Prevents token tampering
2. ✅ **HttpOnly Cookie**: Protects tokens from XSS attacks
3. ✅ **Secure Cookie**: HTTPS-only transmission in production
4. ✅ **SameSite Attribute**: Mitigates CSRF attacks
5. ✅ **Expiration**: Tokens automatically expire after 7 days
6. ✅ **API Key Separation**: Different keys for user auth and internal communication
7. ✅ **Multi-layer Defense**: Middleware + BFF dual checks

### Limitations (Acceptable for Portfolio Use)

- ⚠️ Passwords stored in plain text in environment variables
- ⚠️ No password hashing
- ⚠️ No rate limiting
- ⚠️ No CSRF tokens (mitigated by SameSite attribute)
- ⚠️ No account database or registration

**Additional security measures are required for commercial production use.**

## Usage

### Adding New Accounts

Add to `AUTH_ACCOUNTS` in `.env.local`:

```bash
AUTH_ACCOUNTS='[{"username":"admin","password":"pass123"},{"username":"user1","password":"pass456"},{"username":"user2","password":"pass789"}]'
```

### Temporarily Disabling Authentication

Rename or delete `middleware.ts`:

```bash
mv middleware.ts middleware.ts.bak
```

### Re-enabling Authentication

```bash
mv middleware.ts.bak middleware.ts
```

## FastAPI Integration

This implementation has Next.js BFF handle authentication, allowing FastAPI to focus on business logic.

### Architecture

```
┌─────────────┐
│  Browser    │
└─────────────┘
      │ Cookie: session=<JWT>
      ↓
┌─────────────────────────────┐
│ Next.js (middleware.ts)     │ ← Layer 1: Auth check
│ - Session verification      │
│ - Redirect unauthenticated  │
│   to /login                 │
└─────────────────────────────┘
      │
      ↓
┌─────────────────────────────┐
│ Next.js BFF                 │ ← Layer 2: Re-verification
│ (app/api/chat/route.ts)     │
│ - verifySession()           │
│ - Log user information      │
└─────────────────────────────┘
      │ Header: X-API-Key: xxx
      │ Header: X-User: username
      ↓
┌─────────────────────────────┐
│ FastAPI                     │ ← No auth required
│ - Business logic            │
│ - RAG processing, DB ops    │
└─────────────────────────────┘
```

### FastAPI Implementation (Recommended)

FastAPI doesn't need to implement authentication - just receive user information.

```python
from fastapi import FastAPI, Request, Header
from typing import Optional
import os

app = FastAPI()

# Development environment flag (optional)
ENABLE_AUTH = os.getenv("ENABLE_AUTH", "false") == "true"

@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    x_user: Optional[str] = Header(None, alias="X-User")
):
    """
    Chat API called from Next.js BFF
    Authentication is completed by Next.js, so not required here
    """
    # Log user information (optional)
    username = x_user or "unknown"
    print(f"Chat request from user: {username}")

    # Focus on business logic
    data = await request.json()
    query = data.get("query")
    history = data.get("history", [])

    # RAG processing, etc.
    response = await process_chat(query, history)

    return StreamingResponse(response, media_type="text/event-stream")
```

### Protecting Internal Communication in Production (Optional)

If you want to protect Next.js ↔ FastAPI communication:

**Next.js BFF Side:**

```typescript
// app/api/chat/route.ts
const response = await fetch("http://fastapi-server/api/v1/chat/stream", {
  headers: {
    "Content-Type": "application/json",
    "X-User": session.username,
    "X-API-Key": process.env.INTERNAL_API_KEY, // Added
  },
  body: JSON.stringify(chatRequest),
});
```

**FastAPI Side:**

```python
from fastapi import HTTPException, Depends

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

async def verify_internal_request(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    if ENABLE_AUTH:
        if not x_api_key or x_api_key != INTERNAL_API_KEY:
            raise HTTPException(status_code=401, detail="Unauthorized")
    return True

@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    x_user: Optional[str] = Header(None, alias="X-User"),
    verified: bool = Depends(verify_internal_request)
):
    # ...
```

### Recommended Development Environment Settings

Disable FastAPI authentication during development for free Swagger UI testing:

```python
# FastAPI: main.py
ENABLE_AUTH = os.getenv("ENABLE_AUTH", "false") == "true"

# Enable Swagger UI in development
app = FastAPI(
    docs_url="/docs" if not ENABLE_AUTH else None,
)
```

```.env (FastAPI)
# Development environment
ENABLE_AUTH=false

# Production environment
ENABLE_AUTH=true
INTERNAL_API_KEY=your-secure-api-key-here
```

## Troubleshooting

### Cannot Login

1. Verify `.env.local` file is correctly configured
2. Confirm `AUTH_SECRET` and `AUTH_ACCOUNTS` are set
3. Verify `AUTH_ACCOUNTS` JSON format is correct
4. Restart development server (`npm run dev`)

### Redirected Immediately After Login

1. Verify browser cookies are enabled
2. Check if `AUTH_SECRET` has changed (changing it invalidates existing tokens)
3. Check browser console for errors
4. Verify token hasn't expired

### Environment Variables Not Loading

1. Verify `.env.local` file is in project root
2. Restart development server (`npm run dev`)
3. Check for syntax errors in environment file

## Summary

This authentication implementation has the following characteristics:

### Key Features

- ✅ **Simple**: Minimal necessary functionality only
- ✅ **Educational**: Understand JWT authentication mechanisms
- ✅ **Multi-layer Defense**: Middleware + BFF dual checks
- ✅ **BFF Pattern**: Authentication handled by Next.js, FastAPI focuses on business logic
- ✅ **Extensible**: Can integrate with FastAPI and other backends
- ✅ **Appropriate Security**: Sufficient for portfolio purposes
- ✅ **Environment Variable Management**: Easy password sharing

### Security Levels

**Layer 1: Middleware**

- Immediately blocks unauthenticated users
- Properly excludes static files

**Layer 2: BFF (app/api/chat/route.ts)**

- Re-verifies session on API requests
- Doesn't send unauthenticated requests to external APIs
- Logs user information

**Layer 3: FastAPI (Optional)**

- No authentication required in development (testable with Swagger UI)
- Can protect internal communication with API Key in production

### Use Cases

This implementation is ideal for:

1. ✅ **Portfolio**: Temporary authentication for showing to specific people
2. ✅ **Prototype**: Rapid development and iteration
3. ✅ **Learning**: Understanding JWT authentication and BFF pattern
4. ✅ **Microservices**: Separation of concerns between frontend and backend

This is an ideally balanced implementation for showing a portfolio to specific people.

## Production Considerations

### For Production Use, Consider Adding:

1. **Password Hashing**: Use bcrypt or argon2
2. **Database Storage**: Store users in database
3. **Rate Limiting**: Prevent brute force attacks
4. **HTTPS Enforcement**: Ensure secure communication
5. **Password Complexity**: Enforce strong passwords
6. **Account Lockout**: Lock accounts after failed attempts
7. **Audit Logging**: Log authentication events
8. **Password Reset**: Email-based password recovery
9. **Two-Factor Authentication**: Additional security layer
10. **Session Management**: Active session tracking and revocation

### Current Implementation is Suitable For:

- Portfolio demonstrations
- Internal tools
- Proof of concepts
- Development environments
- Learning projects
- Low-risk applications

**Not suitable for:**

- E-commerce sites
- Financial applications
- Healthcare systems
- Any application handling sensitive user data
- Public-facing production applications requiring compliance

---

## Complete!

JWT-based authentication is fully operational. The system provides appropriate security for portfolio use while maintaining simplicity and educational value.
