import React, { useState, useEffect } from 'react';
import { FullPageProductDetailSkeleton } from '../../../../components/skeletons/FullPageSkeletons';
import { Alert, ActivityIndicator, View } from 'react-native';
import { useNavigation, useRoute } from '@react-navigation/native';
import { useCommonProductForm } from '../../hooks/useCommonProductForm';
import {
  EditProductLayout,
  CommonBasicInfoSection,
  CommonPricingSection,
  CommonInventorySection,
  CommonUnitsSection,
} from '../../components/product-form';
import { BookstoreSpecificationsSection } from '../../components';
import { BookstoreSpecifications, BookstoreProductFormData } from '../../utils/storeTypes';
import { validateBookstoreProduct } from '../../utils/storeValidations';
import { bookstoreProductService } from '../../services/storeProductService';

export const BookstoreEditProductScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const route = useRoute<any>();
  const productId = route.params?.productId || route.params?.id;
  const [isLoadingProduct, setIsLoadingProduct] = useState<boolean>(true);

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

  useEffect(() => {
    if (!productId) {
      setIsLoadingProduct(false);
      return;
    }
    bookstoreProductService
      .getProductById(String(productId))
      .then((res: any) => {
        if (res) {
          updateBasicInfo({
            productName: res.name || res.product_name || '',
            sku: res.sku || res.product_code || '',
            barcode: res.barcode || '',
          });
          updatePricingInfo({
            purchasePrice: String(res.purchase_price_with_tax ?? res.purchase_price ?? ''),
            sellingPrice: String(res.selling_price_with_tax ?? res.selling_price ?? ''),
            gstRate: Number(res.selling_gst_rate ?? res.tax_rate ?? 0),
          });
          updateInventoryInfo({
            openingStock: String(res.available_stock ?? res.stock_quantity ?? '0'),
            minimumStock: String(res.low_stock_qty ?? '5'),
          });
          const attrs = res.attributes || {};
          setSpecifications({
            bookCategory: attrs.book_category || 'Fiction',
            author: attrs.author || '',
            publisher: attrs.publisher || '',
            isbn: attrs.isbn || '',
            edition: attrs.edition || '',
            binding: attrs.binding || 'Paperback',
            language: attrs.language || 'English',
            publicationYear: attrs.publication_year || '',
          });
        }
      })
      .catch(() => {})
      .finally(() => setIsLoadingProduct(false));
  }, [productId]);

  const handleSave = async () => {
    const isCommonValid = validateCommonForm();
    const fullData: BookstoreProductFormData = {
      basic: basicInfo,
      pricing: pricingInfo,
      inventory: inventoryInfo,
      units: unitInfo,
      specifications,
    };
    const storeValidation = validateBookstoreProduct(fullData);
    if (!isCommonValid || !storeValidation.isValid) {
      setErrors((prev) => ({ ...prev, ...storeValidation.errors }));
      Alert.alert('Validation Error', 'Please check required Bookstore fields.');
      return;
    }
    setIsSubmitting(true);
    try {
      await bookstoreProductService.updateProduct(String(productId), {
        name: basicInfo.productName,
        purchase_price_with_tax: parseFloat(pricingInfo.purchasePrice) || 0,
        selling_price_with_tax: parseFloat(pricingInfo.sellingPrice) || 0,
        available_stock: parseFloat(inventoryInfo.openingStock) || 0,
        attributes: {
          book_category: specifications.bookCategory,
          author: specifications.author,
          publisher: specifications.publisher,
          isbn: specifications.isbn,
          edition: specifications.edition,
          binding: specifications.binding,
          language: specifications.language,
          publication_year: specifications.publicationYear,
        },
      });
      Alert.alert('Success', 'Bookstore item updated!', [{ text: 'OK', onPress: () => navigation.goBack() }]);
    } catch (err: any) {
      Alert.alert('Error', err.message || 'Failed to update bookstore item.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoadingProduct) {
    return (
      <View style={{ flex: 1 }}>
        <FullPageProductDetailSkeleton />
      </View>
    );
  }

  return (
    <EditProductLayout
      storeType="bookstore"
      productName={basicInfo.productName}
      sku={basicInfo.sku}
      onUpdate={handleSave}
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
      <CommonPricingSection data={pricingInfo} onChange={updatePricingInfo} errors={errors} />
      <CommonInventorySection data={inventoryInfo} onChange={updateInventoryInfo} errors={errors} />
      <CommonUnitsSection data={unitInfo} onChange={updateUnitInfo} units={units} errors={errors} />
    </EditProductLayout>
  );
};

export default BookstoreEditProductScreen;
