package main

import (
	"context"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"

	"cloud-management-platform/go-service/internal/config"
	"cloud-management-platform/go-service/internal/events"
	"cloud-management-platform/go-service/internal/health"
	"cloud-management-platform/go-service/internal/httpserver"
	"cloud-management-platform/go-service/internal/status"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	cfg, err := config.Load()
	if err != nil {
		logger.Error("invalid configuration", "error", err.Error())
		os.Exit(1)
	}

	store := status.NewStore()
	handler := httpserver.New(
		health.NewRabbitMQChecker(cfg.RabbitMQURL, cfg.ReadyTimeout),
		store,
	)
	httpServer := &http.Server{
		Addr:         ":" + cfg.Port,
		Handler:      handler,
		ReadTimeout:  cfg.ReadTimeout,
		WriteTimeout: cfg.WriteTimeout,
		IdleTimeout:  cfg.IdleTimeout,
	}

	stopCtx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	consumer := events.NewConsumer(cfg.RabbitMQURL, store, logger)
	go consumer.Run(stopCtx)

	go func() {
		logger.Info("go service started", "port", cfg.Port, "env", cfg.Env)
		if serveErr := httpServer.ListenAndServe(); serveErr != nil && !errors.Is(serveErr, http.ErrServerClosed) {
			logger.Error("http server failed", "error", serveErr.Error())
			os.Exit(1)
		}
	}()

	<-stopCtx.Done()

	shutdownCtx, cancel := context.WithTimeout(context.Background(), cfg.ShutdownTimeout)
	defer cancel()
	if err := httpServer.Shutdown(shutdownCtx); err != nil {
		logger.Error("graceful shutdown failed", "error", err.Error())
		os.Exit(1)
	}
	logger.Info("go service stopped")
}
