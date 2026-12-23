package status

import "sync"

type record struct {
	status  string
	version int
	eventID string
}

type Store struct {
	mu       sync.Mutex
	services map[int]record
	seen     map[string]struct{}
}

func NewStore() *Store {
	return &Store{
		services: make(map[int]record),
		seen:     make(map[string]struct{}),
	}
}

func (s *Store) Lookup(serviceID int) string {
	s.mu.Lock()
	defer s.mu.Unlock()
	value, ok := s.services[serviceID]
	if !ok {
		return "unknown"
	}
	return value.status
}

func (s *Store) Apply(serviceID int, eventID string, version int, serviceStatus string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()

	if _, exists := s.seen[eventID]; exists {
		return false
	}
	current, ok := s.services[serviceID]
	if ok && version <= current.version {
		s.seen[eventID] = struct{}{}
		return false
	}

	s.seen[eventID] = struct{}{}
	s.services[serviceID] = record{
		status:  serviceStatus,
		version: version,
		eventID: eventID,
	}
	return true
}
