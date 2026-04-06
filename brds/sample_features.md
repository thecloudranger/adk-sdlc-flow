# Banking Application - Core Features

This document outlines the core features required for the banking application MVP.

## Feature 1: Account Management Service

**Priority:** High
**Feature Tag:** account-management

### User Story

As a bank customer, I want to manage my bank accounts so that I can view balances, create new accounts, and close existing accounts.

### Acceptance Criteria

- Customer can create a new savings account with minimum deposit of $100
- Customer can create a new checking account with no minimum deposit
- System generates unique 10-digit account numbers
- Customer can view all their accounts
- Customer can close an account if balance is zero
- Account status is tracked (Active, Inactive, Closed, Frozen)

### Technical Notes

- Create AccountService class with methods for account lifecycle management
- Implement account number generation using random number with validation
- Add validation for minimum deposit amounts
- Use Spring transaction management for atomic operations
- Account closure should check for zero balance before allowing closure

## Feature 2: Transaction Processing

**Priority:** High
**Feature Tag:** transaction-processing

### User Story

As a bank customer, I want to deposit and withdraw money from my accounts so that I can manage my finances.

### Acceptance Criteria

- Customer can deposit money to any active account
- Customer can withdraw money if sufficient balance exists
- Withdrawal amount cannot exceed available balance
- Each transaction is recorded with timestamp, type, and amount
- Transaction history is maintained for each account
- Insufficient funds should return appropriate error message

### Technical Notes

- Create TransactionService with deposit() and withdraw() methods
- Create Transaction entity with fields: id, accountId, type, amount, timestamp, balance_after
- Implement optimistic locking to prevent race conditions
- Use BigDecimal for all monetary amounts
- Add TransactionRepository with methods to query transaction history
- Consider adding transaction limits (daily withdrawal limit)

## Feature 3: Money Transfer Between Accounts

**Priority:** Medium
**Feature Tag:** account-transfer

### User Story

As a bank customer, I want to transfer money between my accounts so that I can manage my funds efficiently.

### Acceptance Criteria

- Customer can transfer money from one account to another
- Both accounts must belong to the same customer
- Source account must have sufficient balance
- Transfer creates two transactions (debit and credit)
- Transfer operation is atomic (both succeed or both fail)
- Transfer amount must be positive

### Technical Notes

- Extend TransactionService with transfer() method
- Implement @Transactional with proper isolation level
- Validate both accounts belong to same customer
- Create paired transaction records for audit trail
- Consider adding transfer limits or restrictions
- Handle concurrent transfers with proper locking

## Feature 4: Interest Calculation for Savings Accounts

**Priority:** Low
**Feature Tag:** interest-calculation

### User Story

As a savings account holder, I want to earn interest on my balance so that my savings can grow over time.

### Acceptance Criteria

- Savings accounts earn interest based on annual percentage rate (APR)
- Interest is calculated monthly based on daily balance
- Calculated interest is added to account balance
- Interest transactions are recorded in transaction history
- Different account types can have different interest rates
- Interest calculation can be run manually or scheduled

### Technical Notes

- Create InterestService with calculateMonthlyInterest() method
- Interest rate should be configurable per account type
- Use formula: Interest = Principal × (Rate/12) for monthly calculation
- Create scheduled job to run monthly interest calculation
- Consider using Spring @Scheduled for automation
- Store interest rates in application.properties or database
