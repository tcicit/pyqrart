# pyqrart - Artistic QR Code Generator (SVG)

**pyqrart** is a professional Python-based desktop application for creating artistic, high-quality QR codes in SVG format. It combines functionality with design, allowing for deep customization of colors, shapes, and branding.

![Screenshot](screenshot.png)

## Features

- **SVG Export:** Generate scalable vector graphics that remain sharp at any size.
- **Live Preview:** See your changes in real-time as you type or adjust settings.
- **Custom Styling:**
  - Choose between classic **Square** or modern **Round** modules.
  - Full control over foreground and background colors.
  - Support for transparency.
- **Branding:** 
  - Integrate your own **Logo** in the center of the QR code.
  - Automatic error correction level adjustment (Level H) when a logo is used to ensure readability.
- **Advanced Color Palettes:**
  - Load custom color schemes via `palette.yml`.
  - Deterministic color shuffling (colors stay consistent for the same text/seed).
- **Text Annotations:**
  - Add multi-line text below the QR code.
  - Customize font, size, style (Bold/Italic), and alignment (Left/Center/Right).
- **Smart Validation:**
  - Dynamic character counter with limit detection based on QR code capacity.
  - Visual feedback if the text exceeds the maximum storage size.
- **Persistence:** Save and load your design configurations as JSON files.

## Requirements

- Python 3.x
- `qrcode` library
- `PyYAML`

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/pyqrart.git
   cd pyqrart
   ```

2. **Install dependencies:**
   ```bash
   pip install qrcode[pil] PyYAML
   ```

## Usage

Run the application using Python:

```bash
python main.py
```

### Custom Palettes
You can define your own color palettes in the `palette.yml` file. Each palette consists of a list of hex color codes that the app will use to randomly but deterministically color the QR code modules.

## License

This project is licensed under the MIT License - see the LICENSE file for details.