import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import QtQuick
import "components" as Components

ShellRoot {
    id: shell

    property bool switcherVisible: false
    property string focusedMonitor: ""

    function toggleSwitcher() {
        if (switcherVisible) {
            closeSwitcher()
        } else {
            openSwitcher()
        }
    }

    function openSwitcher() {
        detectMonitorProcess.running = true
    }

    function closeSwitcher() {
        switcherVisible = false
    }

    function applyAndClose(path, type) {
        switcherVisible = false
        var scriptPath = Qt.resolvedUrl("scripts/set_wallpaper.sh").toString().replace("file://", "")
        setWallpaperProcess.command = ["bash", scriptPath, path, type, focusedMonitor]
        setWallpaperProcess.running = true
    }

    // Detect focused monitor
    Process {
        id: detectMonitorProcess
        command: ["bash", "-c", "hyprctl monitors -j | python3 -c \"import sys,json; m=next((m for m in json.load(sys.stdin) if m.get('focused')),None); print(m['name'] if m else '')\""]
        running: false

        stdout: SplitParser {
            onRead: function(data) {
                var name = data.trim()
                if (name !== "") {
                    shell.focusedMonitor = name
                    shell.switcherVisible = true
                }
            }
        }
    }

    Process { id: setWallpaperProcess; running: false }

    GlobalShortcut {
        name: "toggleWallpaperSwitcher"
        description: "Toggle parallelogram wallpaper switcher"
        onPressed: shell.toggleSwitcher()
    }

    Variants {
        model: Quickshell.screens

        PanelWindow {
            id: overlay

            required property var modelData
            screen: modelData

            property bool isTarget: modelData.name === shell.focusedMonitor

            anchors {
                top: true
                bottom: true
                left: true
                right: true
            }

            visible: shell.switcherVisible && isTarget
            color: "#000000"
            exclusionMode: ExclusionMode.Ignore
            aboveWindows: true
            focusable: true

            // Crossfade wallpaper preview — two images alternate
            property bool useImageA: true

            function showPreview(path) {
                if (path === "") return
                var src = "file://" + path
                if (useImageA) {
                    previewA.source = src
                } else {
                    previewB.source = src
                }
                useImageA = !useImageA
            }

            Image {
                id: previewA
                anchors.fill: parent
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                z: 0
                opacity: !overlay.useImageA && status === Image.Ready ? 1.0 : 0.0

                Behavior on opacity {
                    NumberAnimation { duration: 600; easing.type: Easing.InOutQuad }
                }
            }

            Image {
                id: previewB
                anchors.fill: parent
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                z: 0
                opacity: overlay.useImageA && status === Image.Ready ? 1.0 : 0.0

                Behavior on opacity {
                    NumberAnimation { duration: 600; easing.type: Easing.InOutQuad }
                }
            }

            // Semi-transparent scrim over the preview for readability
            Rectangle {
                anchors.fill: parent
                color: "#000000"
                opacity: 0.3
                z: 1
            }

            Components.WallpaperSwitcher {
                anchors.fill: parent
                visible: shell.switcherVisible && overlay.isTarget
                focus: shell.switcherVisible && overlay.isTarget
                monitorFilter: shell.focusedMonitor
                z: 2

                onWallpaperSelected: function(path, type) {
                    shell.applyAndClose(path, type)
                }

                onWallpaperPreview: function(path) {
                    overlay.showPreview(path)
                }

                onClosed: shell.closeSwitcher()
            }
        }
    }
}
