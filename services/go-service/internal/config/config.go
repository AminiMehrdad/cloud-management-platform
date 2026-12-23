package config

import (
	"fmt"
	"net/url"
	"os"
	"strconv"
	"strings"
	"time"
)

type Config struct {
	Port            string
	Env             string
	RabbitMQURL     string
	ReadyTimeout    time.Duration
	ReadTimeout     time.Duration
	WriteTimeout    time.Duration
	IdleTimeout     time.Duration
	ShutdownTimeout time.Duration
}

func Load() (Config, error) {
	port := strings.TrimSpace(os.Getenv("GO_SERVICE_PORT"))
	if port == "" {
		port = "8081"
	}
	if _, err := strconv.Atoi(port); err != nil {
		return Config{}, fmt.Errorf("GO_SERVICE_PORT must be a number")
	}

	env := strings.TrimSpace(os.Getenv("GO_SERVICE_ENV"))
	if env == "" {
		env = "development"
	}

	return Config{
		Port:            port,
		Env:             env,
		RabbitMQURL:     strings.TrimSpace(os.Getenv("GO_SERVICE_RABBITMQ_URL")),
		ReadyTimeout:    time.Second,
		ReadTimeout:     5 * time.Second,
		WriteTimeout:    5 * time.Second,
		IdleTimeout:     30 * time.Second,
		ShutdownTimeout: 5 * time.Second,
	}, nil
}

func RabbitMQAddress(rawURL string) (string, error) {
	if rawURL == "" {
		return "", fmt.Errorf("rabbitmq url is empty")
	}
	parsed, err := url.Parse(rawURL)
	if err != nil {
		return "", fmt.Errorf("rabbitmq url is invalid")
	}
	host := parsed.Host
	if host == "" {
		return "", fmt.Errorf("rabbitmq url is invalid")
	}
	if parsed.Port() == "" {
		host = parsed.Hostname() + ":5672"
	}
	return host, nil
}
