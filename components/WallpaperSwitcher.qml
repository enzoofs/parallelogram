import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell.Io

Item {
    id: root

    signal wallpaperSelected(string path, string type)
    signal wallpaperPreview(string path)
    signal closed()

    property string monitorFilter: ""

    // Portrait cards
    property real cardWidth: 200
    property real cardHeight: cardWidth * 5 / 3
    property real skewFactor: 0.12
    property real cardStep: 170  // horizontal distance between card centers
    property int currentIndex: 0

    property string activeColorFilter: ""

    onCurrentIndexChanged: {
        if (filteredModel.count > 0 && currentIndex >= 0 && currentIndex < filteredModel.count) {
            var item = filteredModel.get(currentIndex)
            if (item && item.path) {
                root.wallpaperPreview(item.path)
            }
        }
    }

    ListModel { id: wallpaperModel }
    ListModel { id: filteredModel }

    readonly property var colorBuckets: [
        { name: "all",     color: "#888888", label: "All" },
        { name: "red",     color: "#e74c3c", label: "Red" },
        { name: "orange",  color: "#e67e22", label: "Orange" },
        { name: "yellow",  color: "#f1c40f", label: "Yellow" },
        { name: "lime",    color: "#a4cc35", label: "Lime" },
        { name: "green",   color: "#2ecc71", label: "Green" },
        { name: "teal",    color: "#1abc9c", label: "Teal" },
        { name: "cyan",    color: "#00bcd4", label: "Cyan" },
        { name: "skyblue", color: "#3498db", label: "Sky Blue" },
        { name: "blue",    color: "#2c3ee5", label: "Blue" },
        { name: "indigo",  color: "#6c3483", label: "Indigo" },
        { name: "violet",  color: "#9b59b6", label: "Violet" },
        { name: "pink",    color: "#e91e8c", label: "Pink" },
        { name: "neutral", color: "#7f8c8d", label: "Neutral" }
    ]

    // Load wallpapers
    Process {
        id: loadProcess
        command: ["cat", Qt.resolvedUrl("../data/wallpapers.json").toString().replace("file://", "")]
        running: true

        stdout: SplitParser {
            splitMarker: ""
            onRead: function(data) {
                try {
                    var entries = JSON.parse(data)
                    wallpaperModel.clear()
                    for (var i = 0; i < entries.length; i++) {
                        wallpaperModel.append(entries[i])
                    }
                    console.log("Loaded " + entries.length + " wallpapers")
                    root.filterWallpapers()
                } catch (e) {
                    console.error("Failed to parse wallpapers.json:", e)
                }
            }
        }
    }

    function filterWallpapers() {
        var items = []
        for (var i = 0; i < wallpaperModel.count; i++) {
            var item = wallpaperModel.get(i)

            if (monitorFilter !== "" && item.monitor !== monitorFilter)
                continue
            if (activeColorFilter !== "" && activeColorFilter !== "all" && item.colorBucket !== activeColorFilter)
                continue

            items.push({
                path: item.path,
                thumbPath: item.thumbPath,
                name: item.name,
                colorBucket: item.colorBucket,
                type: item.type,
                tags: item.tags,
                monitor: item.monitor
            })
        }

        // Fisher-Yates shuffle
        for (var j = items.length - 1; j > 0; j--) {
            var k = Math.floor(Math.random() * (j + 1))
            var temp = items[j]
            items[j] = items[k]
            items[k] = temp
        }

        filteredModel.clear()
        for (var m = 0; m < items.length; m++) {
            filteredModel.append(items[m])
        }

        currentIndex = Math.min(currentIndex, Math.max(0, filteredModel.count - 1))

        if (filteredModel.count > 0) {
            var first = filteredModel.get(currentIndex)
            if (first && first.path) {
                root.wallpaperPreview(first.path)
            }
        }
    }

    onMonitorFilterChanged: filterWallpapers()

    // Background click to close
    MouseArea {
        anchors.fill: parent
        z: -1
        onClicked: root.closed()
    }


    // Top bar
    RowLayout {
        id: topBar
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: 24
        height: 36
        spacing: 12
        z: 10

        Text {
            text: "Wallpapers"
            font.pixelSize: 22
            font.weight: Font.Bold
            color: "#ffffff"
        }

        Text {
            text: root.monitorFilter
            font.pixelSize: 12
            color: "#555555"
        }

        Item { Layout.fillWidth: true }

        Text {
            text: filteredModel.count + " / " + wallpaperModel.count
            font.pixelSize: 13
            color: "#888888"
        }
    }

    // Cards area — manual positioning with centralized click handling
    Item {
        id: cardsArea
        anchors.top: topBar.bottom
        anchors.topMargin: 10
        anchors.bottom: bottomBar.top
        anchors.bottomMargin: 10
        anchors.left: parent.left
        anchors.right: parent.right
        clip: true
        z: 5

        property real scrollOffset: -(root.currentIndex * root.cardStep) + (width / 2) - (root.cardWidth / 2)

        Behavior on scrollOffset {
            NumberAnimation { duration: 350; easing.type: Easing.OutCubic }
        }

        // Single MouseArea handles all clicks + hover + wheel
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor

            onClicked: function(mouse) {
                // Compensa metade da largura do card para alinhar o clique ao centro visual
                var cardItemHalfWidth = (root.cardWidth + Math.abs(root.skewFactor * root.cardHeight)) / 2
                var idx = Math.round((mouse.x - cardsArea.scrollOffset - cardItemHalfWidth) / root.cardStep)
                if (idx < 0 || idx >= filteredModel.count) return

                if (idx === root.currentIndex) {
                    var item = filteredModel.get(idx)
                    root.wallpaperSelected(item.path, item.type)
                } else {
                    root.currentIndex = idx
                }
            }

            onWheel: function(wheel) {
                if (wheel.angleDelta.y > 0 && root.currentIndex > 0) {
                    root.currentIndex--
                } else if (wheel.angleDelta.y < 0 && root.currentIndex < filteredModel.count - 1) {
                    root.currentIndex++
                }
            }

            onPositionChanged: function(mouse) {
                var cardItemHalfWidth = (root.cardWidth + Math.abs(root.skewFactor * root.cardHeight)) / 2
                var idx = Math.round((mouse.x - cardsArea.scrollOffset - cardItemHalfWidth) / root.cardStep)
                for (var i = 0; i < cardsRepeater.count; i++) {
                    var card = cardsRepeater.itemAt(i)
                    if (card) card.hovered = (i === idx)
                }
            }

            onExited: {
                for (var i = 0; i < cardsRepeater.count; i++) {
                    var card = cardsRepeater.itemAt(i)
                    if (card) card.hovered = false
                }
            }
        }

        Repeater {
            id: cardsRepeater
            model: filteredModel

            WallpaperCard {
                property int dist: Math.abs(index - root.currentIndex)

                cardWidth: root.cardWidth
                cardHeight: root.cardHeight
                skewFactor: root.skewFactor
                wallpaperPath: model.thumbPath || ""
                wallpaperName: model.name || ""
                wallpaperColor: {
                    for (var i = 0; i < root.colorBuckets.length; i++) {
                        if (root.colorBuckets[i].name === model.colorBucket)
                            return root.colorBuckets[i].color
                    }
                    return "#888888"
                }
                isSelected: index === root.currentIndex
                distanceFromCenter: dist
                cardIndex: index

                x: cardsArea.scrollOffset + index * root.cardStep
                y: (cardsArea.height - height) / 2
                z: isSelected ? 100 : (50 - dist)
            }
        }
    }

    // Bottom bar: color dots + wallpaper name
    Item {
        id: bottomBar
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: 24
        height: 70
        z: 10

        // Selected wallpaper name with pill background
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            width: nameText.contentWidth + 28
            height: 28
            radius: 14
            color: "#33ffffff"

            Text {
                id: nameText
                anchors.centerIn: parent
                text: {
                    if (filteredModel.count === 0) return "No wallpapers found"
                    var item = filteredModel.get(root.currentIndex)
                    return item ? (item.name || "Unnamed") : ""
                }
                font.pixelSize: 14
                font.weight: Font.Medium
                color: "#cccccc"
            }
        }

        // Color filter dots
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            spacing: 5

            Repeater {
                model: root.colorBuckets

                Rectangle {
                    width: 22
                    height: 22
                    radius: 11
                    color: modelData.color
                    border.width: (root.activeColorFilter === modelData.name ||
                                  (root.activeColorFilter === "" && modelData.name === "all")) ? 2 : 0
                    border.color: "#ffffff"
                    opacity: cfMouse.containsMouse ? 1.0 : 0.75
                    scale: cfMouse.containsMouse ? 1.2 : 1.0

                    Behavior on scale { NumberAnimation { duration: 120 } }
                    Behavior on opacity { NumberAnimation { duration: 120 } }

                    MouseArea {
                        id: cfMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: function(mouse) {
                            mouse.accepted = true
                            root.activeColorFilter = modelData.name
                            root.filterWallpapers()
                        }
                    }

                    ToolTip {
                        visible: cfMouse.containsMouse
                        text: modelData.label
                        delay: 300
                    }
                }
            }
        }
    }

    // Keyboard navigation
    Keys.onLeftPressed: {
        if (currentIndex > 0) currentIndex--
    }
    Keys.onRightPressed: {
        if (currentIndex < filteredModel.count - 1) currentIndex++
    }
    Keys.onReturnPressed: {
        var item = filteredModel.get(currentIndex)
        if (item) wallpaperSelected(item.path, item.type)
    }
    Keys.onEscapePressed: closed()
}
