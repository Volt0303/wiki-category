# BFF Authentication Setup Guide

## Implementation Complete

Next.js BFF authentication functionality is now fully implemented!

### What's Implemented

1. ✅ **Session Authentication**: Authentication check via `verifySession()` in `app/api/chat/route.ts`
2. ✅ **API Key Transmission**: Sends `X-API-Key` header for internal communication to FastAPI
3. ✅ **Environment Configuration**: Added `INTERNAL_API_KEY` environment variable
4. ✅ **JWT-based Sessions**: Secure session management with jose library
5. ✅ **Multi-layer Defense**: Middleware + BFF dual authentication checks

---

## Setup Instructions

### 1. Create Environment File

Create a `.env.local` file based on the example:

```bash
# Copy the example file
cp env.local.example .env.local
```

### 2. Configure Environment Variables

Edit `.env.local` and set the following values:

```bash
# Maximum chat history count to send to external API
MAX_CHAT_HISTORY=6

# ===== Authentication Settings =====

# JWT secret key for session signing (32+ characters recommended)
# ⚠️ MUST be changed in production
AUTH_SECRET=your-super-secret-key-at-least-32-characters-long-please-change-this

# Authentication accounts (JSON array format)
# ⚠️ Configure your username and password
AUTH_ACCOUNTS='[{"username":"admin","password":"password123"},{"username":"guest","password":"guestpass456"}]'

# ===== Internal API Communication =====

# API Key for Next.js → FastAPI internal communication
# ⚠️ Use a different value from AUTH_SECRET
INTERNAL_API_KEY=nextjs-to-fastapi-internal-communication-key-please-change-this
```

### 3. Generate Secure Keys

For production environments, generate random keys using the following commands:

```bash
# For AUTH_SECRET (32+ characters)
openssl rand -base64 32

# For INTERNAL_API_KEY
openssl rand -base64 24

# Or use hex format
openssl rand -hex 16
```

Set the generated keys in your `.env.local` file.

### 4. Start Development Server

```bash
npm run dev
```

### 5. Verify Functionality

1. Open http://localhost:3000 in browser
2. Confirm automatic redirect to `/login`
3. Login with credentials from `.env.local`
4. Confirm chat interface loads
5. Verify logout button appears in header
6. Test logout functionality

---

## Security Architecture

```
┌─────────────┐
│  Browser    │
└─────────────┘
      │ Cookie: session=<JWT>
      ↓
┌─────────────────────────────┐
│ Layer 1: Middleware         │
│ (middleware.ts)             │
│ - Session verification      │
│ - Redirect unauthenticated  │
│   to /login                 │
└─────────────────────────────┘
      │ Authenticated
      ↓
┌─────────────────────────────┐
│ Layer 2: BFF                │
│ (app/api/chat/route.ts)     │
│ - verifySession() recheck   │
│ - Return 401 if invalid     │
│ - Log user information      │
└─────────────────────────────┘
      │ Header: X-API-Key: xxx
      │ Header: X-User: username
      ↓
┌─────────────────────────────┐
│ FastAPI                     │
│ - Verify X-API-Key          │
│ - Skip in development       │
│ - Execute business logic    │
└─────────────────────────────┘
```

**Multi-layer Defense Strategy:**

- **Layer 1**: Early blocking at middleware level
- **Layer 2**: Re-verification at API route level
- **Layer 3**: Optional internal API key validation at FastAPI

---

## FastAPI Integration (Required Separately)

FastAPI needs the following implementation:

### 1. Environment Variables

```bash
# .env (FastAPI)

# Development environment
ENABLE_AUTH=false

# Production environment
# ENABLE_AUTH=true
# INTERNAL_API_KEY=<same value as Next.js>
```

### 2. Authentication Code Implementation

```python
import os
from fastapi import FastAPI, HTTPException, Header, Request, Depends
from typing import Optional

app = FastAPI()

# Load environment variables
ENABLE_AUTH = os.getenv("ENABLE_AUTH", "false").lower() == "true"
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

# Authentication dependency
async def verify_internal_request(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    Internal API communication authentication
    Development: Skip authentication
    Production: Verify with API Key
    """
    if ENABLE_AUTH:
        if not x_api_key:
            raise HTTPException(
                status_code=401,
                detail="API Key is required"
            )

        if x_api_key != INTERNAL_API_KEY:
            raise HTTPException(
                status_code=401,
                detail="Invalid API Key"
            )

    return True

# Add authentication to existing endpoint
@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    x_user: Optional[str] = Header(None, alias="X-User"),
    verified: bool = Depends(verify_internal_request)  # ← Added
):
    """
    Chat stream API
    - Development: No authentication (Swagger UI testable)
    - Production: Protected with API Key
    """
    # Log user information (optional)
    username = x_user or "unknown"
    print(f"Chat request from user: {username}")

    # Business logic...
    data = await request.json()
    # ...
```

---

## Troubleshooting

### Cannot Login

**Check:**

1. `.env.local` file exists
2. `AUTH_SECRET` is configured (32+ characters)
3. `AUTH_ACCOUNTS` is in correct JSON format
4. Development server restarted (`npm run dev`)

### Chat Feature Not Working

**Check:**

1. FastAPI server is running
2. FastAPI development environment has `ENABLE_AUTH=false`
3. No errors in browser console
4. No errors in Next.js terminal

### FastAPI Returns 401 Error

**Cause:**

- FastAPI has `ENABLE_AUTH=true` but API Key doesn't match

**Solution:**

1. Development: Set `ENABLE_AUTH=false` in FastAPI `.env`
2. Production: Verify `INTERNAL_API_KEY` matches in both Next.js and FastAPI

### Logged Out Immediately After Login

**Check:**

1. Browser cookies are enabled
2. `AUTH_SECRET` hasn't changed (changing it invalidates existing tokens)
3. Token hasn't expired (default: 7 days)

---

## Environment-Specific Configurations

### Development Environment

**Next.js (.env.local):**

```bash
AUTH_SECRET=dev-jwt-secret-key-for-local-development
AUTH_ACCOUNTS='[{"username":"admin","password":"admin"}]'
INTERNAL_API_KEY=dev-internal-key-123
MAX_CHAT_HISTORY=6
```

**FastAPI (.env):**

```bash
ENABLE_AUTH=false
```

**Benefits:**

- FastAPI can be freely tested with Swagger UI
- Develop without API Key verification
- Faster iteration

### Production Environment

**Next.js (.env.local):**

```bash
AUTH_SECRET=<32+ character random string>
AUTH_ACCOUNTS='[{"username":"viewer","password":"<strong-password>"}]'
INTERNAL_API_KEY=<24+ character random string>
MAX_CHAT_HISTORY=6
```

**FastAPI (.env):**

```bash
ENABLE_AUTH=true
INTERNAL_API_KEY=<same value as Next.js>
```

**Important:**

- `AUTH_SECRET` and `INTERNAL_API_KEY` must be different values
- Use strong passwords
- Rotate keys periodically

---

## Security Best Practices

### ✅ Implemented

1. **JWT Signing**: Prevents token tampering
2. **HttpOnly Cookie**: Protects tokens from XSS attacks
3. **Multi-layer Defense**: Middleware + BFF dual checks
4. **API Key Separation**: Different keys for user auth and internal communication
5. **Early Blocking**: Prevents unauthenticated requests from reaching FastAPI
6. **Secure Cookie**: HTTPS-only in production
7. **SameSite Attribute**: Mitigates CSRF attacks
8. **Expiration**: Tokens automatically expire after 7 days

### ⚠️ Limitations (Acceptable for Portfolio Use)

1. **Plain Text Passwords**: Stored in environment variables (no hashing)
2. **No Rate Limiting**: No protection against brute force attacks
3. **No CSRF Tokens**: Mitigated by SameSite attribute
4. **Simple Account Management**: No database, registration, or password reset

**Note:** Additional security measures required for commercial production use.

---

## File Structure

```
/app
├── middleware.ts                  # Route protection
├── lib/
│   ├── session.ts                # JWT session management
│   └── auth.ts                   # Authentication logic
├── app/
│   ├── login/
│   │   └── page.tsx              # Login page UI
│   ├── api/
│   │   ├── auth/
│   │   │   ├── login/
│   │   │   │   └── route.ts      # Login API
│   │   │   └── logout/
│   │   │       └── route.ts      # Logout API
│   │   └── chat/
│   │       └── route.ts          # BFF with auth check
│   ├── layout.tsx                # Root layout with header
│   └── page.tsx                  # Chat page (protected)
├── components/
│   └── Header.tsx                # Header with logout button
└── env.local.example             # Environment variable example
```

---

## Summary

### Completed Implementation (Next.js Side)

- ✅ User authentication (JWT)
- ✅ Login/logout functionality
- ✅ Middleware-based route protection
- ✅ BFF session re-verification
- ✅ API Key transmission to FastAPI
- ✅ User information logging
- ✅ HttpOnly secure cookies
- ✅ Session expiration (7 days)

### Next Steps (FastAPI Side)

- 🔲 Configure environment variables (`ENABLE_AUTH`, `INTERNAL_API_KEY`)
- 🔲 Implement authentication dependency
- 🔲 Apply authentication to endpoints
- 🔲 Test in development environment
- 🔲 Test in production mode

The Next.js BFF authentication is fully implemented!
Once FastAPI implementation is complete, internal communication will be secured.

---

## Authentication Flow

1. **User accesses app** → Middleware checks session cookie
2. **No valid session** → Redirected to `/login`
3. **User submits credentials** → `/api/auth/login` verifies credentials
4. **Valid credentials** → JWT generated and stored in HttpOnly cookie
5. **User accesses chat** → Middleware validates session → Allowed
6. **User sends message** → BFF re-verifies session → Allowed
7. **BFF calls FastAPI** → Includes `X-API-Key` and `X-User` headers
8. **FastAPI processes** → Returns streaming response
9. **User logs out** → Cookie deleted → Redirected to `/login`

---

## Security Considerations

### What This Protects Against

- ✅ Unauthorized access to chat interface
- ✅ Unauthorized API calls to BFF
- ✅ Unauthorized internal API calls (when FastAPI auth enabled)
- ✅ XSS attacks (HttpOnly cookies)
- ✅ CSRF attacks (SameSite cookies)
- ✅ Token tampering (JWT signing)

### What This Doesn't Protect Against

- ❌ Brute force attacks (no rate limiting)
- ❌ Password sniffing (use HTTPS in production)
- ❌ Session hijacking (use HTTPS + secure cookies)
- ❌ Social engineering attacks

**For production use, implement:**

- Rate limiting (e.g., express-rate-limit)
- HTTPS enforcement
- Password complexity requirements
- Account lockout after failed attempts
- Audit logging
- CSRF tokens (if not using SameSite)

---

## Complete!

Next.js BFF authentication is fully operational. Configure FastAPI to complete the secure internal communication setup.
