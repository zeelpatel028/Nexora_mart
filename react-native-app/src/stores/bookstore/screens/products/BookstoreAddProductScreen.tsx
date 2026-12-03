import React, { useState } from 'react';
import { Alert } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useCommonProductForm } from '../../hooks/useCommonProductForm';
import {
  AddProductLayout,
  CommonBasicInfoSection,
  CommonPricingSection,
  CommonInventorySection,
  CommonUnitsSection,
} from '../../components/product-form';
import { BookstoreSpecificationsSection } from '../../components';
import { BookstoreSpecifications, BookstoreProductFormData } from '../../utils/storeTypes';
import { validateBookstoreProduct } from '../../utils/storeValidations';
import { bookstoreProductService } from '../../services/storeProductService';

export const BookstoreAddProductScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const {
    basicInfo,
    pricingInfo,
    inventoryInfo,
    unitInfo,
    errors,
    setErrors,
    categories,
    brands,
    units,
    updateBasicInfo,
    updatePricingInfo,
    updateInventoryInfo,
    updateUnitInfo,
    validateCommonForm,
    isSubmitting,
    setIsSubmitting,
  } = useCommonProductForm({ storeType: 'bookstore' });

  const [specifications, setSpecifications] = useState<BookstoreSpecifications>({
    bookCategory: 'Fiction',
    author: '',
    publisher: '',
    binding: 'Paperback',
    language: 'English',
  });

  const handleSaveProduct = async () => {
    const isCommonValid = validateCommonForm();
    const fullFormData: BookstoreProductFormData = {
      basic: basicInfo,
      pricing: pricingInfo,
      inventory: inventoryInfo,
      units: unitInfo,
      specifications,
    };
    const storeValidation = validateBookstoreProduct(fullFormData);
    if (!isCommonValid || !storeValidation.isValid) {
      setErrors((prev) => ({ ...prev, ...storeValidation.errors }));
      Alert.alert('Validation Error', 'Please enter required Author and Publisher fields.');
      return;
    }

    setIsSubmitting(true);
    try {
      await bookstoreProductService.createProduct(fullFormData);
      Alert.alert('Success', 'Bookstore item added successfully!', [
        { text: 'OK', onPress: () => navigation.goBack() },
      ]);
    } catch (error: any) {
      Alert.alert('Error', error.message || 'Failed to save bookstore product.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AddProductLayout
      storeType="bookstore"
      title="Add Book / Stationery"
      subtitle="Bookstore Catalog"
      onSave={handleSaveProduct}
      onBack={() => navigation.goBack()}
      isLoading={isSubmitting}
    >
      <CommonBasicInfoSection
        data={basicInfo}
        onChange={updateBasicInfo}
        categories={categories}
        brands={brands}
        errors={errors}
        skuPrefix="BK"
      />
      <BookstoreSpecificationsSection
        specifications={specifications}
        onChange={(u) => setSpecifications((prev) => ({ ...prev, ...u }))}
        errors={errors}
      />
      <CommonPricingSection
        data={pricingInfo}
        onChange={updatePricingInfo}
        errors={errors}
      />
      <CommonInventorySection
        data={inventoryInfo}
        onChange={updateInventoryInfo}
        errors={errors}
      />
      <CommonUnitsSection
        data={unitInfo}
        onChange={updateUnitInfo}
        units={units}
        errors={errors}
      />
    </AddProductLayout>
  );
};

export default BookstoreAddProductScreen;
