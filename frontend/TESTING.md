# Frontend Testing Guide

This document describes how to run tests for the Chat App frontend.

## Prerequisites

Install test dependencies:

```bash
npm install
```

## Running Tests

### Run All Tests

```bash
npm test
```

### Run in Watch Mode

```bash
npm test -- --watch
```

### Run with UI

```bash
npm run test:ui
```

### Run with Coverage

```bash
npm run test:coverage
```

### Run Specific Test File

```bash
npm test -- AuthContext.test.tsx
```

## Test Structure

```
src/test/
├── setup.ts             # Test setup and mocks
└── AuthContext.test.tsx # Auth context tests
```

## Test Coverage

- **Components**: React component rendering and behavior
- **Contexts**: Context providers and hooks
- **Utilities**: Helper functions

## Writing New Tests

1. Create test file with `.test.tsx` or `.test.ts` extension
2. Import testing utilities from `@testing-library/react`
3. Use descriptive test names starting with `test` or `it`
4. Follow AAA pattern: Arrange, Act, Assert

Example:

```typescript
import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'

describe('ComponentName', () => {
  it('should render correctly', () => {
    // Arrange
    render(<Component />)
    
    // Act
    const element = screen.getByTestId('element-id')
    
    // Assert
    expect(element).toBeInTheDocument()
  })
})
```

## Continuous Integration

Tests should pass before merging to main branch.

