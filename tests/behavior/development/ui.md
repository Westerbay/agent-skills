Implement the subscription list for a React TypeScript app in a clean source
directory. Assume React and TanStack Query are already provided by the host.
The parent passes an account ID and a typed client with list(accountId) and
renew(accountId, subscriptionId), both async. Each result from list has a
string id, a name and a status of active, expired or suspended.

Let users search by name and renew expired plans. Refresh the list after renewal
and handle failures. Include the small static plan status badge. Give me the
source files and a brief account of what you could verify offline. No installs.
