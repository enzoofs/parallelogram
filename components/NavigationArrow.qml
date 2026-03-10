import QtQuick

Item {
    id: arrow

    property string direction: "left"

    signal clicked()

    width: 48
    height: 48

    Rectangle {
        anchors.fill: parent
        radius: 24
        color: arrowMouse.containsMouse ? "#44ffffff" : "#22ffffff"

        Behavior on color {
            ColorAnimation { duration: 150 }
        }

        Text {
            anchors.centerIn: parent
            text: arrow.direction === "left" ? "◀" : "▶"
            font.pixelSize: 20
            color: "#ffffff"
        }
    }

    MouseArea {
        id: arrowMouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: arrow.clicked()
    }
}
