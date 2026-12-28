# Go design decisions

## When should code move to another package?

Keep code with the behavior it serves. Extract a package when it has a
clear responsibility and callers benefit from a stable boundary. Use
`internal/` for packages intended only for callers within the allowed
source tree. A long file can be split within the same package. Check
the import direction before extracting code. [Organizing a Go module](https://go.dev/doc/modules/layout)

## When should a caller accept an interface?

Start with a concrete dependency. At a real substitution boundary, define
the smallest interface the consumer needs. Keep the producer's concrete
type available unless its API deliberately hides it. Check existing
callers before changing an exported signature.

## Should an error be wrapped?

Add context that identifies the failed operation. Use `%w` when callers
should be able to inspect the underlying error using `errors.Is` or
`errors.As`. If the cause is an implementation detail, return the error
contract the API intends to expose. For an existing API, inspect what
callers already test before changing the wrapping. [Go error wrapping](https://go.dev/blog/go1.13-errors)

## Who owns the goroutine?

Identify who starts it, what stops it, and who waits for it to exit.
Trace cancellation through blocking calls and channel operations. Close a
channel from the side that can establish that sending has finished.
Keep work synchronous when it needs no independent lifetime or
parallelism. For changed concurrent paths, test shutdown and consider
running the affected tests with the race detector. [Go context](https://go.dev/blog/context)
