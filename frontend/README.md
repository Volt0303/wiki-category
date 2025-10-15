# History Chatbot - Implementation Complete

> **📚 Additional Documentation**
>
> This README provides a general overview of the chatbot application. For detailed information on specific topics, please refer to:
>
> - **[AUTH_IMPLEMENTATION.md](./AUTH_IMPLEMENTATION.md)** - Comprehensive authentication system documentation (JWT, session management, security architecture, FastAPI integration)
> - **[BFF_AUTH_SETUP.md](./BFF_AUTH_SETUP.md)** - Step-by-step authentication setup guide (environment configuration, troubleshooting, security best practices)
> - **[TEST_SUMMARY.md](./TEST_SUMMARY.md)** - Detailed test documentation (test cases, coverage reports, testing strategies)

## 📋 Implementation Overview

### ✅ Completed Features

1. **BFF Layer (`/app/api/chat/route.ts`)**

   - OpenAI-compatible API connection handling
   - `messages` → `ChatRequest` format conversion
   - Streaming response relay
   - Session authentication verification
   - Error handling
   - Chat history limit control (configurable via `MAX_CHAT_HISTORY`)

2. **UI Layer (`/app/page.tsx`)**

   - State management with `useChat()` hook
   - Custom OpenAI SSE Transport implementation
   - Message display with `Conversation` + `Message` components
   - Streaming markdown rendering with `Response` component
   - Input form with shadcn/ui `Textarea` + `Button`
   - Enter key to send, Shift+Enter for line breaks

3. **Authentication System**

   - JWT-based session authentication
   - Login page (`/app/login/page.tsx`)
   - Logout functionality in header
   - Middleware-based route protection (`middleware.ts`)
   - Multi-account support via environment variables

4. **Layout (`/app/layout.tsx`)**
   - `TooltipProvider` integration
   - Header component with logout button
   - Metadata configuration

## 🚀 Getting Started

### 1. Environment Setup

Create a `.env.local` file based on `env.local.example`:

```bash
cp env.local.example .env.local
```

Edit `.env.local` and configure the following variables:

```bash
# ===== API Configuration =====

# Backend API base URL (without trailing slash)
# Development: http://host.docker.internal:8080 (default)
# Production: https://api.production.example.com
CHAT_API_BASE_URL=http://host.docker.internal:8080

# Maximum chat history count to send to external API
MAX_CHAT_HISTORY=6

# ===== Simple Authentication Settings =====
# This authentication is a simple authentication
# without a database for temporary personal use.

# JWT secret key for session signing (32+ characters recommended)
AUTH_SECRET=your-super-secret-key-at-least-32-characters-long-please-change-this

# Authentication accounts (JSON array format)
AUTH_ACCOUNTS='[{"username":"admin","password":"password123"},{"username":"guest","password":"guestpass456"}]'

# ===== Internal API Communication =====

# API Key for Next.js → FastAPI internal communication
INTERNAL_API_KEY=nextjs-to-fastapi-internal-communication-key-please-change-this
```

### 2. Start Development Server

```bash
npm run dev
```

Access http://localhost:3000 in your browser

### 3. External API Requirements

The BFF layer connects to your backend API endpoint. Configure the base URL in `.env.local`:

**Development (default)**:

- Base URL: `http://host.docker.internal:8080`
- Endpoint: `/api/v1/chat/stream`

**Production**:
Set `CHAT_API_BASE_URL` in your environment:

```bash
CHAT_API_BASE_URL=https://api.production.example.com
```

Response format (OpenAI-compatible SSE):

```
data: {"id":"msg_123","choices":[{"delta":{"content":"text"}}]}
data: {"id":"msg_123","choices":[{"delta":{},"finish_reason":"stop"}]}
data: [DONE]
```

## 📁 File Structure

```
/app
├── api/
│   ├── auth/
│   │   ├── login/route.ts        # Login API endpoint
│   │   └── logout/route.ts       # Logout API endpoint
│   └── chat/
│       └── route.ts               # BFF layer (~103 lines)
├── login/
│   └── page.tsx                   # Login page UI
├── page.tsx                       # Chat UI (~305 lines)
├── layout.tsx                     # Root layout with header
└── globals.css                    # Global styles

/components
├── Header.tsx                     # Header with logout button
├── ai-elements/                   # AI Elements components
│   ├── conversation.tsx
│   ├── message.tsx
│   ├── response.tsx
│   └── loader.tsx
└── ui/                            # shadcn/ui components
    ├── textarea.tsx
    ├── button.tsx
    ├── card.tsx
    ├── input.tsx
    ├── label.tsx
    └── tooltip.tsx

/lib
├── auth.ts                        # Authentication logic
├── session.ts                     # JWT session management
└── api/
    ├── historyChatbotAPI.schemas.ts  # Type definitions (orval auto-generated)
    └── fetcher.ts

/middleware.ts                     # Route protection middleware
```

## 🔧 Tech Stack

| Category          | Technology                             |
| ----------------- | -------------------------------------- |
| Framework         | Next.js 15 (App Router)                |
| AI SDK            | @ai-sdk/react (v2), @ai-sdk/openai, ai |
| Authentication    | jose (JWT)                             |
| UI Components     | ai-elements + shadcn/ui                |
| Markdown Renderer | streamdown (via Response)              |
| Type Generation   | orval (auto-generated from OpenAPI)    |
| Styling           | Tailwind CSS + @tailwindcss/typography |
| Testing           | Jest + React Testing Library           |

## 🎯 Key Features

- ✅ Real-time streaming display
- ✅ Markdown rendering (headings, lists, bold, etc.)
- ✅ Automatic conversation history management
- ✅ JWT-based session authentication
- ✅ Login/logout functionality
- ✅ Middleware-based route protection
- ✅ Chat history limit (configurable, default: 6 messages)
- ✅ Enter to send (Shift+Enter for line breaks)
- ✅ Disable input during submission
- ✅ Prevent empty message submission
- ✅ Auto-scroll
- ✅ Responsive design
- ✅ Custom OpenAI SSE Transport for streaming

## 📊 API Request/Response Format

### Request (Frontend → BFF)

```json
{
  "messages": [
    {
      "role": "user",
      "parts": [{ "type": "text", "text": "Tell me about Oda Nobunaga" }]
    },
    {
      "role": "assistant",
      "parts": [{ "type": "text", "text": "Oda Nobunaga was..." }]
    },
    {
      "role": "user",
      "parts": [{ "type": "text", "text": "What about his politics?" }]
    }
  ]
}
```

### Request (BFF → External API)

```json
{
  "query": "What about his politics?",
  "history": [
    { "role": "user", "content": "Tell me about Oda Nobunaga" },
    { "role": "assistant", "content": "Oda Nobunaga was..." }
  ]
}
```

**Note**: Only the most recent `MAX_CHAT_HISTORY` (default: 6) messages are sent to the external API.

### Response (External API → BFF)

```
data: {"id":"msg_123","choices":[{"delta":{"content":"Oda"}}]}
data: {"id":"msg_123","choices":[{"delta":{"content":" Nobunaga"}}]}
data: {"id":"msg_123","choices":[{"delta":{},"finish_reason":"stop"}]}
data: [DONE]
```

## 🔐 Security Architecture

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
│ - Redirect to /login        │
└─────────────────────────────┘
      │ Authenticated
      ↓
┌─────────────────────────────┐
│ Layer 2: BFF                │
│ (app/api/chat/route.ts)     │
│ - verifySession() recheck   │
│ - Return 401 if unauthorized│
│ - Log user information      │
└─────────────────────────────┘
      │ Header: X-API-Key: xxx
      │ Header: X-User: username
      ↓
┌─────────────────────────────┐
│ FastAPI                     │
│ - Verify X-API-Key          │
│ - Skip verification in dev  │
│ - Execute business logic    │
└─────────────────────────────┘
```

## 🧪 Testing

### Run All Tests

```bash
npm test
```

### Test Coverage

```bash
npm run test:coverage
```

### Watch Mode

```bash
npm run test:watch
```

**Test Results**: 18/18 tests passing ✅

- UI Component tests: 12/12 ✅
- API Validation tests: 3/3 ✅
- API History limit tests: 3/3 ✅

See `TEST_SUMMARY.md` for detailed test information.

## ⚠️ Important Notes

1. **External API Endpoint**

   - Configure via `CHAT_API_BASE_URL` environment variable
   - Default: `http://host.docker.internal:8080` (development)
   - Production: Set to your actual API domain (e.g., `https://api.production.example.com`)
   - Endpoint path: `/api/v1/chat/stream` (fixed)
   - Must return OpenAI-compatible SSE format with message IDs
   - If your API uses a different endpoint path, modify the fetch URL in `route.ts`

2. **Authentication**

   - Passwords are stored in plain text in environment variables
   - Suitable for portfolio/demo purposes
   - For production use, implement proper password hashing

3. **Avatar Images**

   - Currently using fallback display (initials)
   - To use custom images, place them in `/public` and update the `src` attribute in `page.tsx`

4. **Error Handling**
   - External API failures return 500 error
   - Error messages are displayed to users (handled automatically by `useChat`)
   - Unauthenticated requests return 401 error and redirect to login

## 🔄 Future Enhancement Possibilities

- 📎 File attachment feature (using `PromptInput`)
- 🎤 Voice input (using `PromptInputSpeechButton`)
- 🔖 Save/load conversations (using Zustand)
- 📚 Display source information (using `Sources` component)
- 🌙 Dark mode toggle
- 🔒 Password hashing and database storage
- 📊 User analytics and logging
- 🌐 Multi-language support

## ✨ Complete!

All implementation is complete. Start with `npm run dev` and try it out!

**Authentication Flow:**

1. Access http://localhost:3000
2. Automatically redirected to `/login`
3. Login with credentials from `.env.local`
4. Chat interface loads
5. Logout button appears in header

**Chat Flow:**

1. Enter your question about world history
2. Press Enter to send (Shift+Enter for line breaks)
3. AI responds with streaming output
4. Markdown is rendered in real-time
5. Conversation history is automatically managed
6. Only recent messages are sent to external API (configurable)

## License

MIT License
