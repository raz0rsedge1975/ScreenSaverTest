package javaFX.gui;
import javafx.animation.Animation;
import javafx.animation.KeyFrame;
import javafx.animation.Timeline;
import javafx.event.ActionEvent;
import javafx.event.EventHandler;
import javafx.scene.layout.BorderPane;
import javafx.util.Duration;

public class MainScreen extends BorderPane {
    //gameloop variables
    private Timeline gameLoop;
    private final DrawScreen center;

    public MainScreen(double width, double height) {
        //main variables
        this.center = new DrawScreen(width, height);
        setCenter();
        runGameLoop();
    }

    private void setCenter() {
        this.setCenter(center);
        // the canvas always has the window's real size (fullscreen, ESC, resize, other monitor)
        center.widthProperty().bind(this.widthProperty());
        center.heightProperty().bind(this.heightProperty());
    }

    private void runGameLoop() {
        EventHandler<ActionEvent> gameUpdate = event
                -> {
            center.update();
            center.draw();
        };
        gameLoop = new Timeline(new KeyFrame(Duration.millis(25.0), gameUpdate));
        gameLoop.setCycleCount(Animation.INDEFINITE);
        gameLoop.play();
    }

    public void stopGameLoop() {
        gameLoop.stop();
        center.stop();
    }

}
