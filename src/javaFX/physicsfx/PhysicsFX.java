package javaFX.physicsfx;

import javaFX.gui.MainScreen;
import javaFX.gui.ScreenDetector;
import javafx.application.Application;
import javafx.geometry.Rectangle2D;
import javafx.stage.Stage;
import javafx.scene.Scene;

public class PhysicsFX extends Application {

//    public static void main(String[] args) {
//        launch(args);
//    }

    @Override
    public void start(Stage primaryStage) {
        // the screen the mouse is on (falls back to the primary screen)
        Rectangle2D screenBounds = new ScreenDetector().detectBounds();

        MainScreen root = new MainScreen(screenBounds.getWidth(), screenBounds.getHeight());
        Scene scene = new Scene(root, screenBounds.getWidth(), screenBounds.getHeight());

        primaryStage.setTitle("PhysX");
        primaryStage.setScene(scene);
        // place the window on that screen first: fullscreen then opens on the same monitor
        primaryStage.setX(screenBounds.getMinX());
        primaryStage.setY(screenBounds.getMinY());
        primaryStage.setFullScreen(true);
        primaryStage.show();

        primaryStage.setOnCloseRequest(e -> root.stopGameLoop());
    }

}
