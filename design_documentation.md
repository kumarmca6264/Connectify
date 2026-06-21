# Connectify Design Documentation

This document provides a comprehensive overview of the design system, page structures, and visual aesthetics of the Connectify Loyalty Points Engine, built around the core theme of **Modern Glassmorphism & Auditable Fintech**.

---

## 🎨 Global Design Tokens

### **Color Palette (Sleek Dark Mode & Neon Accents)**
The design uses a high-contrast, premium dark palette designed to convey cryptographic security and data consistency:
- **Primary Background**: Sleek dark space gradient `linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%)`.
- **Glass Panels**: `rgba(255, 255, 255, 0.03)` with border `rgba(255, 255, 255, 0.08)`.
- **Primary Accent**: `#818cf8` (Indigo/Purple) - Used for primary buttons, focus highlights, and the branding logo icon.
- **Secondary Accent**: `#f472b6` (Neon Pink) - Used for call-to-actions, redemption highlights, and points-related alerts.
- **Feedback & Status Badges**:
  - Credit (Success): `#34d399` (Emerald Green)
  - Debit (Error): `#f87171` (Rose Red)
  - Reversal (Warning): `#fbbf24` (Amber Yellow)
- **Text**:
  - Primary: `#f8fafc` (Slate 50)
  - Secondary: `#94a3b8` (Slate 400)

### **Typography**
- **Default Font**: `Inter` (Google Fonts) - A highly legible, contemporary sans-serif optimized for tabular ledger data.
- **Scale**:
  - **Main Headers**: H2 1.25rem (20px) font-bold
  - **Balance Displays**: 1.75rem (28px) font-extrabold
  - **Ledger Code/ID Label**: 0.85rem (14px) monospaced font
  - **Input Labels**: 0.8rem (13px) font-semibold

### **Iconography**
- **System**: Inline SVG paths
- **Style**: Fine-stroked outlines (`stroke-width: 2`) representing technical data paths and event sequences.

---

## 📱 Page & View Architecture

### **1. Global Navigation**
- **Header**: High-blur translucent navbar (`backdrop-filter: blur(12px)` + `rgba(15, 23, 42, 0.4)`).
- **Branding**: Clean typographic logo featuring a gradient icon box (`L` for Loyalty) indicating connectivity and rewards.
- **API Documentation**: Top-right interactive badge linking directly to the interactive Swagger OpenAPI docs (`/docs`).

### **2. Operations Panel (Left Column)**
Designed as a stacked operations suite containing three high-density, interactive card consoles:
- **Event Ingestion Card**:
  - Auto-generated UUID console (Gen UUID utility button).
  - Inputs for User ID, transaction amount, and event timestamp.
  - Dropdown selecting core transaction events: `Deposit (+10)`, `Purchase (+5)`, `Referral (+20)`, `Withdrawal (+2)`.
- **Reward Redemption Card**:
  - Horizontal selection grid featuring quick-select cards: Coffee Coupon (50 pts), Movie Ticket (100 pts), Gift Card (200 pts).
  - Selected states indicated by a purple backdrop overlay.
- **Reversal Console Card**:
  - Single-field submission targeting event IDs to reverse transaction entries instantly.

### **3. Audit & Ledger Board (Right Column)**
Designed to serve as the single source of truth for administrative and user lookup:
- **User Balance Panel**: 
  - Dynamic indicator displaying verified current points balance with neon color fading.
- **Ledger Transaction Log**:
  - Scrollable, sticky-header table structure visualizing the immutable ledger history.
  - Color-coded action badges (CREDIT, DEBIT, REVERSAL) with matching sign symbols (+/- points).

---

## ✨ Design Format & Effects

### **1. Interaction Design**
- **Glassmorphism**: Used throughout the interface layout panels utilizing `backdrop-blur-md` and double-layer translucent borders.
- **Feedback Toasts**: Auto-dismissing pop-up alerts sliding in from the bottom-right corner, color-coded for success or server exceptions.
- **Micro-Animations**:
  - Smooth scaling transition (`scale-105`) on button and reward item hover actions.
  - Interactive border-color glows on input field focus.

### **2. Responsive Breakpoints**
- **Mobile (<1024px)**: Collapses into a single vertical stream, placing the Operations Panel above the Audit & Ledger Board.
- **Desktop (>1024px)**: Structured as a balanced 1:1.2 dual-column grid with a maximum container boundary of 1400px.
