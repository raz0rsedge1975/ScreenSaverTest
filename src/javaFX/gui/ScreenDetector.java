package javaFX.gui;

import javafx.collections.ObservableList;
import javafx.geometry.Rectangle2D;
import javafx.scene.robot.Robot;
import javafx.stage.Screen;

/**
 * Finds the screen the app should run on: the one the mouse pointer is on when the app starts,
 * so the screen saver opens on the monitor you are looking at. Falls back to the primary screen.
 * Must be called on the JavaFX application thread (e.g. in Application.start()).
 */
public class ScreenDetector {

    public Screen detect() {
        try {
            Robot robot = new Robot();
            ObservableList<Screen> screens =
                    Screen.getScreensForRectangle(robot.getMouseX(), robot.getMouseY(), 1, 1);
            if (!screens.isEmpty()) {
                return screens.get(0);
            }
        } catch (RuntimeException e) {
            // no mouse position available (e.g. some Wayland/remote sessions): use the primary screen
        }
        return Screen.getPrimary();
    }

    public Rectangle2D detectBounds() {
        return detect().getBounds();
    }
}
