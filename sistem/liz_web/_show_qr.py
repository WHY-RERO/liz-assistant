import sys


def main() -> int:
    if len(sys.argv) < 2 or not sys.argv[1].strip():
        return 0
    url = sys.argv[1].strip()
    try:
        import qrcode
    except ImportError:
        return 0

    try:
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.make()
        print("   Telefon kamerasi ile bu QR kodu okut:")
        print()
        qr.print_ascii(invert=True)
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
