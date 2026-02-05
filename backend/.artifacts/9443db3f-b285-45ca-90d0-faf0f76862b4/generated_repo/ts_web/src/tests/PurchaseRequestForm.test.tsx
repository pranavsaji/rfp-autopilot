import { render, screen, fireEvent } from '@testing-library/react';
import PurchaseRequestForm from '../pages/PurchaseRequestForm';

test('procurement officer can create and submit purchase request', () => {
  render(<PurchaseRequestForm />);
  const input = screen.getByLabelText(/item/i);
  fireEvent.change(input, { target: { value: 'Laptop' } });
  const submitButton = screen.getByRole('button', { name: /submit/i });
  fireEvent.click(submitButton);
  expect(screen.getByText(/submission successful/i)).toBeInTheDocument();
});