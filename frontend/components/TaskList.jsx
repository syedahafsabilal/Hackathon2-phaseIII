// frontend/components/TaskList.jsx
// Example component — shows how to use fetchTasks() and addTask() from api.js

'use client';

import { useEffect, useState } from 'react';
import { fetchTasks, addTask, completeTask, deleteTask } from '@/lib/api';

export default function TaskList({ userId }) {
  const [tasks, setTasks]   = useState([]);
  const [title, setTitle]   = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState(null);

  useEffect(() => {
    fetchTasks(userId)
      .then(setTasks)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [userId]);

  async function handleAdd(e) {
    e.preventDefault();
    if (!title.trim()) return;
    try {
      const task = await addTask(userId, title.trim());
      setTasks((prev) => [task, ...prev]);
      setTitle('');
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleComplete(taskId) {
    try {
      const updated = await completeTask(userId, taskId);
      setTasks((prev) => prev.map((t) => (t.id === taskId ? updated : t)));
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleDelete(taskId) {
    try {
      await deleteTask(userId, taskId);
      setTasks((prev) => prev.filter((t) => t.id !== taskId));
    } catch (e) {
      setError(e.message);
    }
  }

  if (loading) return <p>Loading tasks…</p>;

  return (
    <div>
      <h2>My Tasks</h2>

      {error && <p style={{ color: 'red' }}>{error}</p>}

      <form onSubmit={handleAdd} style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="New task…"
          style={{ flex: 1, padding: '6px 10px' }}
        />
        <button type="submit">Add</button>
      </form>

      <ul style={{ listStyle: 'none', padding: 0 }}>
        {tasks.map((task) => (
          <li
            key={task.id}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              marginBottom: 8,
              opacity: task.is_completed ? 0.5 : 1,
            }}
          >
            <input
              type="checkbox"
              checked={task.is_completed}
              disabled={task.is_completed}
              onChange={() => handleComplete(task.id)}
            />
            <span style={{ flex: 1, textDecoration: task.is_completed ? 'line-through' : 'none' }}>
              {task.title}
            </span>
            <button onClick={() => handleDelete(task.id)}>Delete</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
