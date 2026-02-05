import { render } from '@testing-library/react';
import { axe, toHaveNoViolations } from 'jest-axe';
import PurchaseRequestForm from '../pages/PurchaseRequestForm';

describe('Accessibility tests', () => {
  expect.extend(toHaveNoViolations);

  test('PurchaseRequestForm is accessible', async () => {
    const { container } = render(<PurchaseRequestForm />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});