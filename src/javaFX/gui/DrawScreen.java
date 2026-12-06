package javaFX.gui;
import java.util.*;
import javaFX.domain.Attractor;
import javaFX.domain.Particle;
import javafx.animation.Animation;
import javafx.animation.KeyFrame;
import javafx.animation.Timeline;
import javafx.scene.canvas.Canvas;
import javafx.scene.canvas.GraphicsContext;
import javafx.scene.effect.BlendMode;
import javafx.scene.input.MouseButton;
import javafx.scene.paint.Color;
import javafx.util.Duration;

public class DrawScreen extends Canvas {

    private GraphicsContext gtx;

    private int amount_particles = 0;
    private final int particles_per_click = 1000;

    private final List<Particle> particles;
    private Attractor attractor;

    // moves the attractor to a random spot every 5 seconds; runs on the JavaFX thread (no extra thread)
    private final Timeline attractorWander =
            new Timeline(new KeyFrame(Duration.seconds(5), e -> moveAttractorRandomly()));

    public DrawScreen(double width, double height) {
        particles = new ArrayList<>();
        init(width, height);
        build();
    }

    private void init(double width, double height) {
        this.setWidth(width);
        this.setHeight(height);
        gtx = this.getGraphicsContext2D();
        attractorWander.setCycleCount(Animation.INDEFINITE);

        // the size can change after start (fullscreen, ESC, other monitor): repaint the background
        // and keep the attractor on the visible area
        this.widthProperty().addListener((obs, oldV, newV) -> onResize());
        this.heightProperty().addListener((obs, oldV, newV) -> onResize());
    }


    private void build() {
        attractor = new Attractor(this.getWidth() / 2, this.getHeight() / 2);

        this.setOnMouseDragged(e -> {
            if (e.getButton() == MouseButton.PRIMARY) {
                attractor.setX(e.getX());
                attractor.setY(e.getY());
            }

        });

        clearBackground();


        this.setOnMouseClicked(e -> {
            //get type of mouse click
            MouseButton button = e.getButton();

            //if left mouse click, start moving the attractor around (started only once)
            if (button == MouseButton.PRIMARY) {
                if (attractorWander.getStatus() != Animation.Status.RUNNING) {
                    moveAttractorRandomly();
                    attractorWander.play(); //alle 5 sekunden...
                }

//                attractor.setX(e.getX());
//                attractor.setY(e.getY());
            }

            //else if rightclick, create particles

            else if (button == MouseButton.SECONDARY) {
                if (amount_particles + particles_per_click <= 40000) {
                    amount_particles += particles_per_click;
                    for (int i = 0; i < particles_per_click; i++) {
                        createParticle(e.getX(), e.getY(), attractor);
                    }
                }

            }
        });
    }

    private void moveAttractorRandomly() {
        attractor.setX(Math.random() * this.getWidth());
        attractor.setY(Math.random() * this.getHeight());
    }

    private void onResize() {
        clearBackground();
        attractor.setX(Math.min(attractor.getPos().getX(), this.getWidth()));
        attractor.setY(Math.min(attractor.getPos().getY(), this.getHeight()));
    }

    private void clearBackground() {
        gtx.setFill(Color.rgb(0, 0, 0, 1));
        gtx.setGlobalAlpha(1.);
        gtx.fillRect(0, 0, this.getWidth(), this.getHeight());
    }

    private void createParticle(double x, double y, Attractor a) {
        Particle p = new Particle(x, y, a);
        particles.add(p);
    }

    public void draw() {

        gtx.setFill(Color.rgb(0, 0, 0, 0.9));
        gtx.fillRect(0, 0, this.getWidth(), this.getHeight());
        particles.forEach(p -> {
            p.draw(gtx);
        });

        attractor.draw(gtx);
        gtx.fillText("Particles: " + amount_particles, 20, 20);
        //Particle on top covering underlaying particle
        gtx.setGlobalBlendMode(BlendMode.SRC_OVER);
    }

    public void update() {
        double width = this.getWidth();
        double height = this.getHeight();
        particles.forEach(p -> p.update(width, height));
    }

    public void stop() {
        attractorWander.stop();
    }

}
