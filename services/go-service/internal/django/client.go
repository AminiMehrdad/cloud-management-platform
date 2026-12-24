package django

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strings"
	"sync"
	"time"
)

var (
	ErrNotFound    = errors.New("service not found")
	ErrUnavailable = errors.New("django api unavailable")
)

type Client struct {
	apiBase    string
	healthURL  string
	username   string
	password   string
	httpClient *http.Client

	mu          sync.Mutex
	accessToken string
}

type loginResponse struct {
	AccessToken string `json:"access_token"`
}

type serviceResponse struct {
	Status string `json:"status"`
}

func NewClient(apiBase string, username string, password string, timeout time.Duration) (*Client, error) {
	normalized, origin, err := normalizeAPIBase(apiBase)
	if err != nil {
		return nil, err
	}
	if strings.TrimSpace(username) == "" || password == "" {
		return nil, fmt.Errorf("panel username and password are required")
	}
	if timeout <= 0 {
		timeout = 5 * time.Second
	}

	return &Client{
		apiBase:   normalized,
		healthURL: origin + "/health/live/",
		username:  username,
		password:  password,
		httpClient: &http.Client{
			Timeout: timeout,
		},
	}, nil
}

func (c *Client) Ready(ctx context.Context) bool {
	request, err := http.NewRequestWithContext(ctx, http.MethodGet, c.healthURL, nil)
	if err != nil {
		return false
	}
	response, err := c.httpClient.Do(request)
	if err != nil {
		return false
	}
	defer response.Body.Close()
	_, _ = io.Copy(io.Discard, response.Body)
	return response.StatusCode == http.StatusOK
}

func (c *Client) ServiceStatus(ctx context.Context, serviceID int) (string, error) {
	status, err := c.fetchServiceStatus(ctx, serviceID, false)
	if err == nil {
		return status, nil
	}
	if !errors.Is(err, errUnauthorized) {
		return "", err
	}
	return c.fetchServiceStatus(ctx, serviceID, true)
}

var errUnauthorized = errors.New("unauthorized")

func (c *Client) fetchServiceStatus(ctx context.Context, serviceID int, forceLogin bool) (string, error) {
	token, err := c.token(ctx, forceLogin)
	if err != nil {
		return "", err
	}

	request, err := http.NewRequestWithContext(
		ctx,
		http.MethodGet,
		fmt.Sprintf("%s/services/%d/", c.apiBase, serviceID),
		nil,
	)
	if err != nil {
		return "", ErrUnavailable
	}
	request.Header.Set("Accept", "application/json")
	request.Header.Set("Authorization", "Bearer "+token)

	response, err := c.httpClient.Do(request)
	if err != nil {
		return "", ErrUnavailable
	}
	defer response.Body.Close()

	body, err := io.ReadAll(response.Body)
	if err != nil {
		return "", ErrUnavailable
	}

	switch response.StatusCode {
	case http.StatusOK:
		var payload serviceResponse
		if err := json.Unmarshal(body, &payload); err != nil || payload.Status == "" {
			return "", ErrUnavailable
		}
		return payload.Status, nil
	case http.StatusNotFound:
		return "", ErrNotFound
	case http.StatusUnauthorized:
		c.clearToken()
		return "", errUnauthorized
	default:
		return "", ErrUnavailable
	}
}

func (c *Client) token(ctx context.Context, forceLogin bool) (string, error) {
	c.mu.Lock()
	defer c.mu.Unlock()

	if !forceLogin && c.accessToken != "" {
		return c.accessToken, nil
	}

	payload, err := json.Marshal(map[string]string{
		"username": c.username,
		"password": c.password,
	})
	if err != nil {
		return "", ErrUnavailable
	}

	request, err := http.NewRequestWithContext(
		ctx,
		http.MethodPost,
		c.apiBase+"/auth/login/",
		bytes.NewReader(payload),
	)
	if err != nil {
		return "", ErrUnavailable
	}
	request.Header.Set("Accept", "application/json")
	request.Header.Set("Content-Type", "application/json")
	request.Header.Set("X-Token-Delivery", "body")

	response, err := c.httpClient.Do(request)
	if err != nil {
		return "", ErrUnavailable
	}
	defer response.Body.Close()

	body, err := io.ReadAll(response.Body)
	if err != nil {
		return "", ErrUnavailable
	}
	if response.StatusCode != http.StatusOK {
		return "", ErrUnavailable
	}

	var decoded loginResponse
	if err := json.Unmarshal(body, &decoded); err != nil || decoded.AccessToken == "" {
		return "", ErrUnavailable
	}
	c.accessToken = decoded.AccessToken
	return c.accessToken, nil
}

func (c *Client) clearToken() {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.accessToken = ""
}

func normalizeAPIBase(raw string) (string, string, error) {
	trimmed := strings.TrimRight(strings.TrimSpace(raw), "/")
	if trimmed == "" {
		return "", "", fmt.Errorf("GO_DJANGO_API_BASE_URL is required")
	}
	if strings.HasSuffix(trimmed, "/api") {
		trimmed += "/v1"
	}
	if !strings.HasSuffix(trimmed, "/api/v1") {
		return "", "", fmt.Errorf("GO_DJANGO_API_BASE_URL must end with /api or /api/v1")
	}
	origin := strings.TrimSuffix(trimmed, "/api/v1")
	if origin == "" {
		return "", "", fmt.Errorf("GO_DJANGO_API_BASE_URL is invalid")
	}
	return trimmed, origin, nil
}
