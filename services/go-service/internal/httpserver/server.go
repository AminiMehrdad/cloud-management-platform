package httpserver

import (
	"context"
	"errors"
	"net/http"
	"strconv"
	"strings"

	"cloud-management-platform/go-service/internal/django"
	"cloud-management-platform/go-service/internal/health"
)

type StatusReader interface {
	ServiceStatus(ctx context.Context, serviceID int) (string, error)
}

type Server struct {
	checker health.Checker
	reader  StatusReader
}

func New(checker health.Checker, reader StatusReader) http.Handler {
	server := &Server{checker: checker, reader: reader}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health/live/", server.live)
	mux.HandleFunc("GET /health/ready/", server.ready)
	mux.HandleFunc("GET /health/", server.health)
	return withCORS(mux)
}

func (s *Server) live(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

func (s *Server) ready(w http.ResponseWriter, r *http.Request) {
	if s.checker != nil && s.checker.Ready(r.Context()) {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
		return
	}
	writeJSON(w, http.StatusServiceUnavailable, map[string]string{"status": "unavailable"})
}

func (s *Server) health(w http.ResponseWriter, r *http.Request) {
	rawID := strings.TrimSpace(r.URL.Query().Get("service_id"))
	if rawID == "" {
		writeJSON(w, http.StatusOK, map[string]string{"status": "healthy"})
		return
	}

	serviceID, err := strconv.Atoi(rawID)
	if err != nil || serviceID <= 0 {
		writeError(w, http.StatusBadRequest, "validation_error", "service_id must be a positive integer.")
		return
	}

	serviceStatus, err := s.reader.ServiceStatus(r.Context(), serviceID)
	if errors.Is(err, django.ErrNotFound) {
		writeError(w, http.StatusNotFound, "not_found", "Resource not found.")
		return
	}
	if err != nil {
		writeError(w, http.StatusBadGateway, "upstream_unavailable", "Django API is unavailable.")
		return
	}

	writeJSON(w, http.StatusOK, map[string]any{
		"status":         "healthy",
		"service_id":     serviceID,
		"service_status": serviceStatus,
	})
}
