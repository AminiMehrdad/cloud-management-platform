package config

import (
	"fmt"
	"os"
	"strconv"
	"strings"
	"time"
)

type Config struct {
	Port            string
	Env             string
	DjangoAPIBase   string
	PanelUsername   string
	PanelPassword   string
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

	djangoAPIBase := strings.TrimSpace(os.Getenv("GO_DJANGO_API_BASE_URL"))
	if djangoAPIBase == "" {
		return Config{}, fmt.Errorf("GO_DJANGO_API_BASE_URL is required")
	}

	username := strings.TrimSpace(os.Getenv("PANEL_USERNAME"))
	password := os.Getenv("PANEL_PASSWORD")
	if username == "" || password == "" {
		return Config{}, fmt.Errorf("PANEL_USERNAME and PANEL_PASSWORD are required")
	}

	return Config{
		Port:            port,
		Env:             env,
		DjangoAPIBase:   djangoAPIBase,
		PanelUsername:   username,
		PanelPassword:   password,
		ReadyTimeout:    time.Second,
		ReadTimeout:     5 * time.Second,
		WriteTimeout:    5 * time.Second,
		IdleTimeout:     30 * time.Second,
		ShutdownTimeout: 5 * time.Second,
	}, nil
}
