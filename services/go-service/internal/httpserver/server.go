package httpserver

import (
	"net/http"
	"strconv"
	"strings"

	"cloud-management-platform/go-service/internal/health"
	"cloud-management-platform/go-service/internal/status"
)

type Server struct {
	checker health.Checker
	store   *status.Store
}

func New(checker health.Checker, store *status.Store) http.Handler {
	server := &Server{checker: checker, store: store}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health/live/", server.live)
	mux.HandleFunc("GET /health/ready/", server.ready)
	mux.HandleFunc("GET /health/", server.health)
	return mux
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

	serviceStatus, ok := s.store.Lookup(serviceID)
	if !ok {
		writeError(w, http.StatusNotFound, "not_found", "The requested resource was not found.")
		return
	}

	writeJSON(w, http.StatusOK, map[string]any{
		"status":         "healthy",
		"service_id":     serviceID,
		"service_status": serviceStatus,
	})
}
