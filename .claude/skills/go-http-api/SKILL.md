---
name: go-http-api
description: HTTP API development in Go with net/http - handlers, routing, middleware, JSON decoding and validation, error responses, server and client timeouts, httptest. Use when designing, implementing or reviewing HTTP endpoints or clients.
---

# HTTP API development

Guidance for when HTTP work is approved. Standard library first: `net/http` routing supports methods and path wildcards since Go 1.22. A third-party router or framework is a dependency and an architecture decision; it needs an ADR and approval.

## Contract first

The API contract (paths, methods, request and response bodies, status codes, error format) is agreed and written down before parallel implementation starts. The frontend-engineer owns the contract as consumers see it; the backend-engineer owns the behaviour behind it. Changing a published contract is a public API change and needs approval.

## Handlers are thin adapters

A handler does four things: decode, validate, call the domain, encode. No business rules, no SQL.

```go
type createNoteRequest struct {
	Title string `json:"title"`
}

type noteResponse struct {
	ID    string `json:"id"`
	Title string `json:"title"`
}

type NoteCreator interface {
	CreateNote(ctx context.Context, title string) (id string, err error)
}

func handleCreateNote(svc NoteCreator) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
		dec := json.NewDecoder(r.Body)
		dec.DisallowUnknownFields()

		var req createNoteRequest
		if err := dec.Decode(&req); err != nil {
			http.Error(w, "malformed request body", http.StatusBadRequest)
			return
		}
		if strings.TrimSpace(req.Title) == "" {
			http.Error(w, "title is required", http.StatusUnprocessableEntity)
			return
		}

		id, err := svc.CreateNote(r.Context(), req.Title)
		if err != nil {
			// Log err with the request ID here; never send it to the client.
			http.Error(w, "internal error", http.StatusInternalServerError)
			return
		}

		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusCreated)
		_ = json.NewEncoder(w).Encode(noteResponse{ID: id, Title: req.Title}) // headers are already sent
	}
}
```

- Request and response structs are transport types, separate from domain types.
- Limit body size. Reject unknown fields. Validate every field at this boundary.
- Use `r.Context()` for everything downstream, so a disconnected client cancels the work.
- Dependencies arrive through a constructor or closure, never a global.

## Routing

```go
func routes(svc NoteCreator) http.Handler {
	mux := http.NewServeMux()
	mux.Handle("POST /v1/notes", handleCreateNote(svc))
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	})
	return mux
}
```

Read path parameters with `r.PathValue("id")`. Version in the path (`/v1`).

## Errors

- One error format for the whole API, defined once. RFC 9457 problem details is a sound default.
- One function maps domain errors to status codes. Handlers do not invent mappings.
- 4xx responses say what the client can fix. 5xx responses reveal nothing internal; log the detail with a request ID and return that ID.

## Middleware

`func(http.Handler) http.Handler`, composed in a fixed, documented order. Outermost first: panic recovery, request ID, logging, authentication, authorisation, rate limiting. Authorisation is enforced server-side for every route; a route is denied unless it is explicitly allowed.

## Server

Never use `http.ListenAndServe` or a zero-value `http.Server` in production paths: they have no timeouts.

```go
func newServer(addr string, h http.Handler) *http.Server {
	return &http.Server{
		Addr:              addr,
		Handler:           h,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       15 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
		MaxHeaderBytes:    1 << 20,
	}
}
```

Shut down with `Server.Shutdown` and a bounded context (see `go-context-concurrency`).

## Clients

- Never `http.DefaultClient` or `http.Get`: no timeout. Construct a client with a `Timeout` and share it.
- Build requests with `http.NewRequestWithContext`.
- Always `defer resp.Body.Close()`, and bound how much you read with `io.LimitReader`.
- Check the status code before decoding.
- A URL influenced by user input is an SSRF risk (see `go-security`).

## Testing

- Handlers: `httptest.NewRequest` and `httptest.NewRecorder`, with a fake of the consumer-side interface.
- Wiring and middleware: `httptest.NewServer` with the real router.
- Table-drive status codes and bodies for success, malformed input, validation failure, unauthorised, forbidden, not found, and internal error.

## Checklist

- [ ] Contract agreed and documented before implementation.
- [ ] Body size limited, unknown fields rejected, input validated.
- [ ] Authentication and authorisation enforced server-side on every route.
- [ ] No internal error text in responses.
- [ ] Server timeouts set; clients have timeouts and close bodies.
- [ ] Tests cover success and each failure class.

## Related skills

`go-error-handling`, `go-context-concurrency`, `go-security`, `go-testing`, `go-documentation`.
