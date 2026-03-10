#!/usr/bin/env bash
# Set wallpaper using swww (static) or mpvpaper (video)
# Usage: set_wallpaper.sh <path> <type> [output]
# If output is not specified, sets on all outputs

WALLPAPER_PATH="$1"
WALLPAPER_TYPE="${2:-static}"
OUTPUT="${3:-}"

if [ -z "$WALLPAPER_PATH" ]; then
    echo "Usage: $0 <wallpaper_path> [static|video] [output]"
    exit 1
fi

if [ ! -f "$WALLPAPER_PATH" ]; then
    echo "Error: File not found: $WALLPAPER_PATH"
    exit 1
fi

case "$WALLPAPER_TYPE" in
    static)
        if command -v swww &>/dev/null; then
            args=(
                "$WALLPAPER_PATH"
                --transition-type grow
                --transition-duration 1
                --transition-fps 60
            )
            if [ -n "$OUTPUT" ]; then
                args+=(--outputs "$OUTPUT")
            fi
            swww img "${args[@]}"
        else
            echo "Error: swww not found"
            exit 1
        fi
        ;;
    video)
        if command -v mpvpaper &>/dev/null; then
            target="${OUTPUT:-DP-1}"
            pkill -f "mpvpaper.*$target" 2>/dev/null
            mpvpaper -o "no-audio loop" "$target" "$WALLPAPER_PATH" &
            disown
        else
            echo "Error: mpvpaper not found"
            exit 1
        fi
        ;;
    *)
        echo "Error: Unknown type: $WALLPAPER_TYPE"
        exit 1
        ;;
esac

echo "Wallpaper set: $WALLPAPER_PATH ($WALLPAPER_TYPE) on ${OUTPUT:-all}"
