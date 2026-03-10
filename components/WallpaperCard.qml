import QtQuick
import QtQuick.Effects

Item {
    id: card

    property real cardWidth: 200
    property real cardHeight: 333
    property real skewFactor: 0.12
    property string wallpaperPath: ""
    property string wallpaperName: ""
    property string wallpaperColor: "#888888"
    property bool isSelected: false
    property int distanceFromCenter: 0
    property int cardIndex: 0
    property bool hovered: false

    width: cardWidth + Math.abs(skewFactor * cardHeight)
    height: cardHeight + 20

    // Depth based on distance from selected
    scale: isSelected ? 1.08 : Math.max(0.75, 1.0 - distanceFromCenter * 0.04)
    opacity: isSelected ? 1.0 : Math.max(0.4, 0.85 - distanceFromCenter * 0.08)

    Behavior on scale {
        NumberAnimation { duration: 300; easing.type: Easing.OutCubic }
    }
    Behavior on opacity {
        NumberAnimation { duration: 300; easing.type: Easing.OutCubic }
    }

    Item {
        id: cardContent
        anchors.centerIn: parent
        width: cardWidth
        height: cardHeight

        // Parallelogram skew
        transform: Matrix4x4 {
            matrix: Qt.matrix4x4(
                1, card.skewFactor, 0, 0,
                0, 1, 0, 0,
                0, 0, 1, 0,
                0, 0, 0, 1
            )
        }

        // Rounded mask
        layer.enabled: true
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: ShaderEffectSource {
                sourceItem: Rectangle {
                    width: cardContent.width
                    height: cardContent.height
                    radius: 10
                }
            }
        }

        // Background gradient fallback
        Rectangle {
            anchors.fill: parent
            radius: 10
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.lighter(card.wallpaperColor, 1.2) }
                GradientStop { position: 1.0; color: Qt.darker(card.wallpaperColor, 1.4) }
            }
        }

        // Wallpaper thumbnail
        Image {
            id: thumbImage
            anchors.fill: parent
            source: card.wallpaperPath !== "" ? "file://" + card.wallpaperPath : ""
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            visible: status === Image.Ready

            opacity: status === Image.Ready ? 1.0 : 0.0
            Behavior on opacity {
                NumberAnimation { duration: 200 }
            }
        }

        // Color indicator bar at the bottom
        Rectangle {
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            height: 4
            color: card.wallpaperColor
        }

        // Selection border
        Rectangle {
            anchors.fill: parent
            radius: 10
            color: "transparent"
            border.width: card.isSelected ? 2 : 0
            border.color: "#ffffff"

            Behavior on border.width {
                NumberAnimation { duration: 200 }
            }
        }

        // Hover highlight
        Rectangle {
            anchors.fill: parent
            radius: 10
            color: card.hovered && !card.isSelected ? "#18ffffff" : "transparent"

            Behavior on color {
                ColorAnimation { duration: 150 }
            }
        }
    }
}
