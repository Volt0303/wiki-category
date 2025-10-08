import '@testing-library/jest-dom';
import { TextEncoder, TextDecoder } from 'util';

// グローバルポリフィル
global.TextEncoder = TextEncoder;
global.TextDecoder = TextDecoder;

// Web Streams API のポリフィル
if (typeof global.ReadableStream === 'undefined') {
  const { ReadableStream, WritableStream, TransformStream } = require('node:stream/web');
  global.ReadableStream = ReadableStream;
  global.WritableStream = WritableStream;
  global.TransformStream = TransformStream;
}

// TextEncoderStream / TextDecoderStream のポリフィル
if (typeof global.TextEncoderStream === 'undefined') {
  const { TextEncoderStream, TextDecoderStream } = require('node:stream/web');
  global.TextEncoderStream = TextEncoderStream;
  global.TextDecoderStream = TextDecoderStream;
}

// MessagePort のモック
if (typeof global.MessagePort === 'undefined') {
  global.MessagePort = class MessagePort {
    postMessage() {}
    addEventListener() {}
    removeEventListener() {}
    start() {}
    close() {}
  };
  global.MessageChannel = class MessageChannel {
    constructor() {
      this.port1 = new global.MessagePort();
      this.port2 = new global.MessagePort();
    }
  };
}

// Fetch API のポリフィル
if (typeof global.Request === 'undefined') {
  const { Request, Response, Headers, FormData } = require('undici');
  global.Request = Request;
  global.Response = Response;
  global.Headers = Headers;
  global.FormData = FormData;
}

// グローバルモック
global.ResizeObserver = jest.fn().mockImplementation(() => ({
  observe: jest.fn(),
  unobserve: jest.fn(),
  disconnect: jest.fn(),
}));

// IntersectionObserverのモック（Conversationコンポーネント用）
global.IntersectionObserver = jest.fn().mockImplementation(() => ({
  observe: jest.fn(),
  unobserve: jest.fn(),
  disconnect: jest.fn(),
}));

// matchMediaのモック
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: jest.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: jest.fn(),
    removeListener: jest.fn(),
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
    dispatchEvent: jest.fn(),
  })),
});

