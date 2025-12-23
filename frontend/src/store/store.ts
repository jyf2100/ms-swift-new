import { configureStore } from '@reduxjs/toolkit'
import trainingReducer from './trainingSlice'

export const store = configureStore({
  reducer: {
    training: trainingReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: false,
    }),
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch

