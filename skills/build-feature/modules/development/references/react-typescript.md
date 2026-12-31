# React / TypeScript organization

## Feature boundaries

For a searchable users table with an edit action, organize the feature by the
responsibilities it needs.

```text
features/users/
  users-table.container.tsx       Connect routing and behavior to view props
  users-table.view.tsx            Render table states and compose controls
  components/users-search.tsx     Search field and events
  components/users-pagination.tsx Buttons and page announcement
  hooks/use-users-table.ts        Search, navigation, edit state and retry
  queries/list-users.ts           Read requests, keys and cache options
  mutations/update-user.ts        Write request and cache invalidation
  schemas/edit-user.ts            Validate form input
  lib/users-pagination.ts         Pure calculations for page availability
```

For example, the hook uses the query result and pagination function to prepare
`canGoNext` and `onNextPage`. The view passes them to the pagination control.
The control can render with props alone, without a router, API client or cache.
Keep props with the component and extract types only where consumers share a contract.
Reuse existing route loaders, actions and schemas where they already own this work.
Omit any role the feature does not need.

## Handlers before JSX

```tsx
function UsersPagination({ canGoNext, onNextPage, nextLabel }: UsersPaginationProps) {
  return <Button type="button" disabled={!canGoNext} onClick={onNextPage}>{nextLabel}</Button>
}
```

The hook that owns navigation accounts for pending requests in `canGoNext`
and supplies the named handler as `onNextPage`.

```tsx
async function handleNextPage() {
  if (!canGoNext) return
  if (hasCachedNextPage) {
    setPageIndex(pageIndex + 1)
    return
  }
  await loadNextPage(pageIndex + 1)
}
```

Avoid `onClick={() => void handleNextPage()}` when a direct reference suffices.
Handle errors in orchestration or the chosen query mechanism. An asynchronous
callback's type must reflect its promise when consumers need to await it. Do not
add `useCallback` automatically: stabilize references only when a consumer or
measurement justifies it.

## Typed options without assertions

Specify generics explicitly when inference narrows a type too far:

```ts
function getNextPageCursor<T>(page: CursorPage<T>): string | undefined {
  return page.nextCursor ?? undefined
}

return infiniteQueryOptions<
  CursorPage<T>, Error, TData, QueryKey, string | undefined
>({
  ...options,
  initialPageParam: undefined,
  getNextPageParam: getNextPageCursor<T>,
})
```

The `CursorPage` type, page limits and response schema belong to the shared
contract. The wrapper must preserve useful native options such as `select`,
`enabled` and `staleTime`. Validate untrusted data before use; static typing alone
does not validate an external response.

## State, cache and navigation

- Derive rows and available actions from received pages. Store only necessary
  interaction state, such as the requested page.
- Keep columns and an empty array stable when the table library depends on their
  identity; do not add memoization everywhere.
- Use the same unique ordering in the cursor predicate and the query. `limit + 1`
  detects the next page without counting the entire list.
- Include page size, filters and relevant context in the query key. Pass the
  cancellation signal to the HTTP client and respect private-cache eviction.
- Do not advance the displayed page when loading fails. Preserve available rows.
  A retry must load the failed page even if the user has returned to an earlier page.
- Preserve semantic HTML, labels, loading announcements and keyboard navigation.
  Splitting components must not degrade accessibility or mobile rendering.

## Meaningful validation

Adapt existing tests to cover the first/last page, returning without an unnecessary
request, an error followed by retry, retry after backward navigation, preservation
of generic options and changes to cache parameters. Use an owned, isolated test
database for persistence tests. A pure component extraction does not require a
test that duplicates its JSX.
