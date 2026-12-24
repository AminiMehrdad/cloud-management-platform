package health

import "context"

type Checker interface {
	Ready(ctx context.Context) bool
}
