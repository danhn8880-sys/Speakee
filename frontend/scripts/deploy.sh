npm run build                    # Build mới
pkill -f "serve -s dist"        # Kill server cũ
serve -s dist -l 3000 &         # Start lại