package status

type Store struct {
	services map[int]string
}

func NewSampleStore() *Store {
	return &Store{
		services: map[int]string{
			125: "active",
			501: "active",
			502: "suspended",
		},
	}
}

func (s *Store) Lookup(serviceID int) (string, bool) {
	value, ok := s.services[serviceID]
	return value, ok
}
