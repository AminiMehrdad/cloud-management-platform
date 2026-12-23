FROM golang:1.22-alpine AS build

WORKDIR /src
COPY services/go-service/go.mod services/go-service/go.sum ./
RUN go mod download
COPY services/go-service ./
RUN CGO_ENABLED=0 GOOS=linux go build -o /out/go-service ./cmd/server

FROM alpine:3.21

RUN apk add --no-cache wget
COPY --from=build /out/go-service /usr/local/bin/go-service

EXPOSE 8081

ENTRYPOINT ["/usr/local/bin/go-service"]
